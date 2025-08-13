import frappe
from frappe import _
import os
import requests
import json
from datetime import datetime

@frappe.whitelist(allow_guest=True)
def check_api_status():
    """
    Check if the OCR API server is available
    """
    external_api_url = "http://10.10.2.69:8001/health"
    try:
        response = requests.get(external_api_url, timeout=5)
        response.raise_for_status()
        return {"status": "up", "message": "OCR API server is available"}
    except requests.exceptions.RequestException:
        return {"status": "down", "message": "OCR API server is currently unavailable. Please try again later or contact support."}

@frappe.whitelist(allow_guest=True)
def get_document_data(docname):
    """
    Fetch the latest document data for polling
    """
    try:
        if not frappe.db.exists("Purchase Booking Request", docname):
            return {"status": "error", "message": f"Document {docname} not found"}
        
        doc = frappe.get_doc("Purchase Booking Request", docname)
        data = {
            "vendor_name": doc.vendor_name,
            "invoice_no": doc.invoice_no,
            "invoice_date": doc.invoice_date,
            "company": doc.company,
            "posting_date": doc.posting_date,
            "reference": doc.reference,
            "period": doc.period,
            "amount": doc.amount,
            "tax_amount": doc.tax_amount,
            "remark": doc.remark,
            "purchase_booking_tax_details": [
                {"tax_account": row.tax_account, "amount": row.amount}
                for row in doc.get("purchase_booking_tax_details", [])
            ],
            "modified": doc.modified
        }
        return {"status": "success", "data": data}
    except Exception as e:
        return {"status": "error", "message": f"Failed to fetch document data: {str(e)}"}

@frappe.whitelist(allow_guest=True)
def send_file_to_external_api(docname):
    """
    Sends uploaded file to external OCR API and updates the Purchase Booking Request.
    """
    try:
        if not frappe.db.exists("DocType", "Purchase Booking Request"):
            return {"status": "error", "message": "Doctype 'Purchase Booking Request' not found"}

        if not frappe.db.exists("Purchase Booking Request", docname):
            return {"status": "error", "message": f"Document {docname} not found"}

        # Check API status
        api_status = check_api_status()
        if api_status["status"] == "down":
            return {"status": "error", "message": api_status["message"]}

        doc = frappe.get_doc("Purchase Booking Request", docname)
        if not doc.upload_file:
            return {"status": "error", "message": "No file uploaded"}

        file_doc = frappe.get_doc("File", {"file_url": doc.upload_file})
        file_path = file_doc.get_full_path()
        if not os.path.exists(file_path):
            return {"status": "error", "message": f"File not found: {file_path}"}

        with open(file_path, "rb") as f:
            f.read(1)  # Verify file is readable

        filename = os.path.basename(file_path)
        external_api_url = "http://10.10.2.69:8001/parse_invoices"
        # api_key = frappe.get_site_config().get("ocr_api_key")
		api_key = "invoice-parser-2025-secure-key"
        if not api_key:
            return {"status": "error", "message": "OCR API key not configured"}

        headers = {
            "x-api-key": api_key,
            "User-Agent": "Frappe/1.0",
            "Accept": "application/json"
        }
        with open(file_path, "rb") as f:
            files = {"file": (filename, f, "application/pdf")}
            response = requests.post(external_api_url, files=files, headers=headers, timeout=120)
            response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        if not content_type.startswith("application/json"):
            return {"status": "error", "message": f"Non-JSON response: {content_type}"}

        extracted_json = response.json()
        if not extracted_json.get("parsed_invoices"):
            return {"status": "error", "message": "OCR API returned empty 'parsed_invoices'"}

        extracted_data = extracted_json["parsed_invoices"][0]
        result = set_extracted_json_internal(docname, extracted_data)
        return result

    except Exception as e:
        return {"status": "error", "message": f"OCR Processing failed: {str(e)}"}

def convert_date_format(date_str):
    """
    Converts 'DD-MM-YYYY' or 'YYYY-MM-DD' to datetime.date object.
    """
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%d-%m-%Y").date()
    except ValueError:
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            return None

def set_extracted_json_internal(docname, data):
    """
    Update document with extracted OCR data
    """
    try:
        if not frappe.db.exists("DocType", "Purchase Booking Request"):
            return {"status": "error", "message": "Doctype 'Purchase Booking Request' not found"}

        if not frappe.db.exists("Purchase Booking Request", docname):
            return {"status": "error", "message": f"Document {docname} not found"}

        meta = frappe.get_meta("Purchase Booking Request")
        date_updates = {}
        for date_field in ["invoice_date", "posting_date"]:
            if data.get(date_field) and data.get(date_field) != "":
                converted_date = convert_date_format(data[date_field])
                if converted_date:
                    date_updates[date_field] = converted_date

        company_mapping = {
            "Meril Life Science India Pvt.Ltd.": "Meril Life Science Pvt Ltd",
            "Meril": "Meril Life Science Pvt Ltd"
        }
        company_value = ""
        if "company" in data:
            original = data["company"]
            mapped_company = company_mapping.get(original, original)
            if frappe.db.exists("Company", mapped_company):
                company_value = mapped_company

        field_mapping = {
            "vendor_name": "vendor_name",
            "invoice_no": "invoice_no",
            "invoice_date": "invoice_date",
            "company": "company",
            "posting_date": "posting_date",
            "reference": "reference",
            "period": "period",
            "amount": "amount",
            "tax_amount": "tax_amount",
            "remark": "remark"
        }

        updates = {}
        for api_field, doctype_field in field_mapping.items():
            if data.get(api_field) is not None and data.get(api_field) != "" and meta.has_field(doctype_field):
                value = data.get(api_field, "")
                if api_field == "company":
                    updates[doctype_field] = company_value
                elif api_field in ["invoice_date", "posting_date"]:
                    if api_field in date_updates:
                        updates[doctype_field] = date_updates[api_field]
                else:
                    updates[doctype_field] = value

        for field, value in updates.items():
            frappe.db.set_value("Purchase Booking Request", docname, field, value)

        if "tax_details" in data and meta.has_field("purchase_booking_tax_details"):
            frappe.db.delete("Tax Details", {"parent": docname})
            for row in data["tax_details"]:
                if all(k in row for k in ["tax_account", "amount"]):
                    tax_doc = frappe.get_doc({
                        "doctype": "Tax Details",
                        "parent": docname,
                        "parenttype": "Purchase Booking Request",
                        "parentfield": "purchase_booking_tax_details",
                        "tax_account": row.get("tax_account"),
                        "amount": row.get("amount")
                    })
                    tax_doc.insert(ignore_permissions=True)

        frappe.db.commit()
        return {"status": "success", "message": f"Document {docname} updated successfully"}

    except Exception as e:
        return {"status": "error", "message": f"Failed to update document: {str(e)}"}
