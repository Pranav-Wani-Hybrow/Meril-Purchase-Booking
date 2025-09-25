import frappe

def on_communication_update(doc, method):
    if doc.workflow_state == "Approved":
        if doc.sent_or_received == "Received" and doc.has_attachment:
            if not frappe.db.exists("Purchase Booking Request", {"reference_communication": doc.name}):
                files = frappe.get_all("File", filters={
                    "attached_to_doctype": "Communication",
                    "attached_to_name": doc.name
                }, fields=["file_url"])

                for file in files:
                    pbr = frappe.new_doc("Purchase Booking Request")
                    pbr.upload_file = file["file_url"]
                    pbr.reference_communication = doc.name
                    pbr.company = doc.custom_company
                    pbr.year = doc.custom_year 

                    pbr.insert(ignore_permissions=True)

                frappe.db.commit()




# import frappe

# def on_communication_update(doc, method):
#     if doc.workflow_state == "Approved":
#         if doc.sent_or_received == "Received" and doc.has_attachment:
#             if not frappe.db.exists("Purchase Booking Request", {"reference_communication": doc.name}):
#                 files = frappe.get_all("File", filters={
#                     "attached_to_doctype": "Communication",
#                     "attached_to_name": doc.name
#                 }, fields=["file_url"])

#                 for file in files:
#                     pbr = frappe.new_doc("Purchase Booking Request")
#                     pbr.upload_file = file["file_url"]
#                     pbr.reference_communication = doc.name
#                     pbr.insert(ignore_permissions=True)

#                 frappe.db.commit()