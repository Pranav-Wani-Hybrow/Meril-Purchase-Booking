import frappe
import os
import zipfile
import tempfile
from frappe.utils.file_manager import save_file

@frappe.whitelist()
def extract_zip_and_load_pdfs(docname):
    doc = frappe.get_doc("Bulk Upload PBR PDF", docname)

    if not doc.zip_file:
        frappe.throw("Please upload a zip file first.")

    file_doc = frappe.get_doc("File", {"file_url": doc.zip_file})
    file_url = file_doc.file_url

    base_path = frappe.get_site_path("private", "files") if file_doc.is_private else frappe.get_site_path("public", "files")
    filename = os.path.basename(file_url)
    file_path = os.path.join(base_path, filename)

    if not zipfile.is_zipfile(file_path):
        frappe.throw("Uploaded file is not a valid zip file.")

    added_files = []
    with zipfile.ZipFile(file_path, 'r') as zip_ref:
        with tempfile.TemporaryDirectory() as extract_path:
            zip_ref.extractall(extract_path)

            for root, dirs, files in os.walk(extract_path):
                for filename in files:
                    full_path = os.path.join(root, filename)
                    if os.path.isfile(full_path):
                        try:
                            with open(full_path, 'rb') as f:
                                saved_file = save_file(filename, f.read(), "Bulk Upload PBR PDF", docname, is_private=1)
                            if not any(f.attach_pdf == saved_file.file_url for f in doc.upload_file):
                                doc.append("upload_file", {
                                    "pdf_name": filename,
                                    "attach_pdf": saved_file.file_url,
                                    "is_processed": 0
                                })
                                added_files.append({
                                    "pdf_name": filename,
                                    "attach_pdf": saved_file.file_url
                                })
                        except Exception as e:
                            frappe.log_error(f"Error processing file {filename}: {e}")

    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {"status": "success", "added_files": added_files}


@frappe.whitelist()
def create_pbr_entries(docname):
    doc = frappe.get_doc("Bulk Upload PBR PDF", docname)
    updated = False

    for row in doc.upload_file:
        if not row.get("is_processed"):
            if not frappe.db.exists("Purchase Booking Request", {"attach_pdf": row.attach_pdf}):
                new_pbr = frappe.new_doc("Purchase Booking Request")
                new_pbr.upload_file = row.attach_pdf
                # new_pbr.vendor_id = "DEFAULT"
                # new_pbr.amount = 0
                # new_pbr.company_code = "Default Company"
                new_pbr.workflow_state = "Open"
                # new_pbr.attach_pdf = row.attach_pdf
                new_pbr.insert(ignore_permissions=True)

                row.is_processed = 1
                updated = True

    if updated:
        doc.save(ignore_permissions=True)
        frappe.db.commit()

    return "success"

