import frappe
from frappe import _
from datetime import datetime
import requests
import os
from urllib.parse import quote

ZOHO_CLIENT_ID = "1000.L5ZK0CBJU8YT401QYI9A94TWB34Y1Q"
ZOHO_CLIENT_SECRET = "c7ebc664840110f3e222a07684469ef633d0a1f29a"
ZOHO_REDIRECT_URI = "https://your-erpnext-domain/api/method/purchase_booking.api.sync_zoho_folder.zoho_auth_redirect"  # Replace with your ERPNext domain
ZOHO_SCOPE = "WorkDrive.files.READ,WorkDrive.files.CREATE,WorkDrive.team.READ"
ZOHO_AUTH_URL = "https://accounts.zoho.in/oauth/v2/auth"
ZOHO_TOKEN_URL = "https://accounts.zoho.in/oauth/v2/token"
ZOHO_API_DOMAIN = "https://www.zohoapis.in"  # Adjust for your region (e.g., .com, .in, .eu)

@frappe.whitelist()
def get_auth_url():
    try:
        return f"{ZOHO_AUTH_URL}?scope={quote(ZOHO_SCOPE)}&client_id={ZOHO_CLIENT_ID}&response_type=code&access_type=offline&redirect_uri={quote(ZOHO_REDIRECT_URI)}"
    except Exception as e:
        frappe.throw(_("Failed to generate Zoho auth URL: {0}").format(str(e)))

@frappe.whitelist()
def zoho_auth_redirect(code):
    if not code:
        frappe.throw(_("Authorization code is required"))
    
    try:
        response = requests.post(ZOHO_TOKEN_URL, data={
            "code": code,
            "redirect_uri": ZOHO_REDIRECT_URI,
            "client_id": ZOHO_CLIENT_ID,
            "client_secret": ZOHO_CLIENT_SECRET,
            "grant_type": "authorization_code"
        })
        response.raise_for_status()
        token_data = response.json()

        if "access_token" in token_data:
            frappe.db.set_value("Integration Settings", "Integration Settings", "zoho_access_token", token_data["access_token"])
            frappe.db.set_value("Integration Settings", "Integration Settings", "zoho_refresh_token", token_data.get("refresh_token"))
            frappe.db.commit()
            sync_from_zoho_drive()  # Trigger sync after authorization
            return "Authorization successful. Sync initiated."
        else:
            frappe.throw(_("Failed to obtain access token: {0}").format(token_data.get("error", "Unknown error")))
    except Exception as e:
        frappe.throw(_("Authorization failed: {0}").format(str(e)))

@frappe.whitelist()
def refresh_access_token():
    refresh_token = frappe.db.get_single_value("Integration Settings", "zoho_refresh_token")
    if not refresh_token:
        frappe.throw(_("No refresh token found. Please re-authenticate."))
    
    try:
        response = requests.post(ZOHO_TOKEN_URL, data={
            "refresh_token": refresh_token,
            "client_id": ZOHO_CLIENT_ID,
            "client_secret": ZOHO_CLIENT_SECRET,
            "grant_type": "refresh_token"
        })
        response.raise_for_status()
        token_data = response.json()
        
        if "access_token" in token_data:
            frappe.db.set_value("Integration Settings", "Zoho", "zoho_access_token", token_data["access_token"])
            frappe.db.commit()
            return token_data["access_token"]
        else:
            frappe.throw(_("Failed to refresh access token: {0}").format(token_data.get("error", "Unknown error")))
    except Exception as e:
        frappe.throw(_("Token refresh failed: {0}").format(str(e)))

@frappe.whitelist()
def sync_from_zoho_drive():
    try:
        # Validate Integration Settings
        if not frappe.db.exists("DocType", "Integration Settings"):
            frappe.throw(_("Integration Settings doctype not found. Please create it."))
        access_token = frappe.db.get_single_value("Integration Settings", "zoho_access_token")
        if not access_token:
            frappe.throw(_("No access token found. Please authenticate with Zoho."))

        folder_id = frappe.db.get_single_value("Integration Settings", "zoho_folder_id")
        if not folder_id:
            frappe.throw(_("Zoho folder ID not configured in Integration Settings."))

        headers = {"Authorization": f"Zoho-oauthtoken {access_token}"}
        url = f"{ZOHO_API_DOMAIN}/drive/api/v1/files?parent_id={folder_id}"
        response = requests.get(url, headers=headers)
        
        if response.status_code == 401:  # Unauthorized, try refreshing token
            access_token = refresh_access_token()
            headers["Authorization"] = f"Zoho-oauthtoken {access_token}"
            response = requests.get(url, headers=headers)
        
        response.raise_for_status()
        files = response.json().get("data", [])

        if not files:
            frappe.msgprint(_("No new files found in Zoho WorkDrive folder."))
            return "No files to sync"

        for f in files:
            if not frappe.db.exists("Synced Zoho Files", {"zoho_file_id": f["id"]}):
                # Download file
                file_download_url = f"{ZOHO_API_DOMAIN}/drive/api/v1/files/{f['id']}/download"
                file_resp = requests.get(file_download_url, headers=headers)
                file_resp.raise_for_status()

                # Save file using ERPNext's File doctype
                file_name = f"{f['id']}_{f['name']}"  # Avoid name conflicts
                file_doc = frappe.get_doc({
                    "doctype": "File",
                    "file_name": file_name,
                    "is_private": 1,
                    "content": file_resp.content,
                    "attached_to_doctype": "Purchase Booking Request",
                    "attached_to_field": "upload_file"
                })
                file_doc.save()
                
                # Create PBR entry
                new_doc = frappe.get_doc({
                    "doctype": "Purchase Booking Request",
                    "upload_file": file_doc.name  # Use File record's name for Attach field
                })
                new_doc.insert()

                # Track synced file
                frappe.get_doc({
                    "doctype": "Synced Zoho Files",
                    "zoho_file_id": f["id"],
                    "file_name": f["name"],
                    "synced_at": frappe.utils.now_datetime()
                }).insert()

        frappe.db.commit()
        frappe.msgprint(_("Zoho Drive sync completed. {0} files processed.").format(len(files)))
        return "Sync complete"
    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(message=f"Zoho sync failed: {str(e)}", title="Zoho WorkDrive Sync Error")
        frappe.throw(_("Sync failed: {0}").format(str(e)))