import frappe
from frappe.model.document import Document
from datetime import datetime

from frappe.utils import formatdate

class PurchaseBookingRequest(Document):
    def validate(self):
        old_doc = self.get_doc_before_save()
        previous_state = old_doc.workflow_state if old_doc else None
        
        # if not self.company:
        #     frappe.throw("Please select a Company")

        if self.workflow_state == "Booked": 
            if not self.document_number:
                frappe.throw("Document Number is required.")

        if self.workflow_state != previous_state:
            if self.workflow_state == "Proceed For Booking":
                self.auto_assign_booker()

            if self.workflow_state == "Booked":
                self.auto_assign_approver()

            if self.workflow_state == "Booking Approved":
                self.close_related_todos()
                if self.upload_file:
                    file_record = frappe.get_all(
                    "File",
                    filters = {"file_url": self.upload_file},
                    fields  = ["name", "file_name"],
                    limit   = 1
                )
                if file_record:
                    old_name = file_record[0]["name"]
                    ext = file_record[0]["file_name"].rsplit(".", 1)[-1]
                    new_name = f"{self.document_number} - {formatdate(self.posting_date)} - {self.vendor_name}.{ext}"

                    frappe.rename_doc("File", old_name, new_name, force = True, merge = False)
                    file_doc = frappe.get_doc("File", new_name)
                    file_doc.file_name = new_name
                    file_doc.save(ignore_permissions=True)

    # def before_save(self):
    #     if self.workflow_state == "Proceed For Booking":
    #         new_name = f"{self.custom_abbr}-2025-26-{self.vendor_name}-{self.invoice_no}"
            
    #         if self.name != new_name:
    #             frappe.rename_doc(self.doctype, self.name, new_name, force=True)



    def auto_assign_booker(self):
        # Avoid duplicate ToDo
        existing_todo = frappe.get_all("ToDo", filters={
            "reference_type": self.doctype,
            "reference_name": self.name,
            "description": "Auto-assigned for booking",
            "status": "Open"
        })
        if existing_todo:
            return

        users = frappe.get_all("Has Role", filters={"role": "Booking User"}, fields=["parent"])

        filtered_users = []
        for user in users:
            if frappe.db.get_value('User', user['parent'], 'enabled') == 1:
                user_company = frappe.db.get_value('User Permission', {
                    'user': user['parent'],
                    'allow': 'Company'
                }, 'for_value')
                if user_company == self.company:
                    filtered_users.append(user['parent'])

        if not filtered_users:
            frappe.throw("No enabled 'Booking User' found for this company to assign")

        min_todo_user = None
        min_todo_count = None
        for user in filtered_users:
            todo_count = frappe.db.count("ToDo", {"allocated_to": user, "status": "Open"})
            if min_todo_count is None or todo_count < min_todo_count:
                min_todo_count = todo_count
                min_todo_user = user

        create_todo_for_user(
            doctype=self.doctype,
            name=self.name,
            assign_to=min_todo_user,
            description='Auto-assigned for booking'
        )

    def auto_assign_approver(self):
        # Avoid duplicate ToDo
        existing_todo = frappe.get_all("ToDo", filters={
            "reference_type": self.doctype,
            "reference_name": self.name,
            "description": "Auto-assigned for Approval",
            "status": "Open"
        })
        if existing_todo:
            return

        users = frappe.get_all("Has Role", filters={"role": "Booking Approver"}, fields=["parent"])

        filtered_users = []
        for user in users:
            if frappe.db.get_value('User', user['parent'], 'enabled') == 1:
                user_company = frappe.db.get_value('User Permission', {
                    'user': user['parent'],
                    'allow': 'Company'
                }, 'for_value')
                if user_company == self.company:
                    filtered_users.append(user['parent'])

        if not filtered_users:
            frappe.throw("No enabled 'Booking Approver' found for this company to assign")

        min_todo_user = None
        min_todo_count = None
        for user in filtered_users:
            todo_count = frappe.db.count("ToDo", {"allocated_to": user, "status": "Open"})
            if min_todo_count is None or todo_count < min_todo_count:
                min_todo_count = todo_count
                min_todo_user = user

        create_todo_for_user(
            doctype=self.doctype,
            name=self.name,
            assign_to=min_todo_user,
            description='Auto-assigned for Approval'
        )

    def close_related_todos(self):
        todos = frappe.get_all(
            "ToDo",
            filters={
                "reference_type": self.doctype,
                "reference_name": self.name,
                "status": "Open"
            },
            fields=["name"]
        )
        for todo in todos:
            frappe.db.set_value("ToDo", todo.name, "status", "Closed")

def create_todo_for_user(doctype, name, assign_to, description):
    todo = frappe.get_doc({
        "doctype": "ToDo",
        "owner": assign_to,
        "allocated_to": assign_to, 
        "reference_type": doctype,
        "reference_name": name,
        "description": description,
        "status": "Open"
    })
    todo.insert(ignore_permissions=True)
    frappe.db.commit()
    frappe.msgprint(f"ToDo created and assigned to {assign_to} successfully.")