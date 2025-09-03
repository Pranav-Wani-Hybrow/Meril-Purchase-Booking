import frappe
from frappe.model.document import Document
from datetime import datetime
from frappe.utils import formatdate

class PurchaseBookingRequest(Document):
    def validate(self):
        old_doc = self.get_doc_before_save()
        previous_state = old_doc.workflow_state if old_doc else None

        if self.workflow_state == "Booked": 
            if not self.document_number:
                frappe.throw("Document Number is required.")

        if self.workflow_state != previous_state:
            if self.workflow_state == "Proceed For Booking":
                self.auto_assign_booker()

            if self.workflow_state == "Booked":
                self.auto_assign_approver()

            if self.workflow_state == "Booking Approved":
                unresolved = [q for q in self.purchase_booking_query if q.status == "Open"]
                if unresolved:
                    frappe.throw("Cannot approve booking until all queries are resolved.")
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
                # user_company = frappe.db.get_value('User Permission', {
                #     'user': user['parent'],
                #     'allow': 'Company'
                # }, 'for_value')
                # if user_company == self.company:
                #     filtered_users.append(user['parent'])
                user_companies = frappe.get_all(
                    "User Permission",
                    filters={"user": user["parent"], "allow": "Company"},
                    pluck="for_value"
                )

                if not user_companies or self.company in user_companies:
                    filtered_users.append(user["parent"])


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
                # user_company = frappe.db.get_value('User Permission', {
                #     'user': user['parent'],
                #     'allow': 'Company'
                # }, 'for_value')
                # if user_company == self.company:
                #     filtered_users.append(user['parent'])
                user_companies = frappe.get_all(
                    "User Permission",
                    filters={"user": user["parent"], "allow": "Company"},
                    pluck="for_value"
                )

                if not user_companies or self.company in user_companies:
                    filtered_users.append(user["parent"])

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
    frappe.msgprint(f"assigned to {assign_to} successfully.")



# This is query part to raise the query between booker and approver
@frappe.whitelist()
def raise_query(docname, query_text, related_field):
    doc = frappe.get_doc("Purchase Booking Request", docname)

    # Find the booker (same as before)
    booker_todo = frappe.get_all(
        "ToDo",
        filters={
            "reference_type": "Purchase Booking Request",
            "reference_name": doc.name,
            "description": "Auto-assigned for booking"
        },
        fields=["allocated_to"],
        limit=1
    )
    if not booker_todo:
        frappe.throw("No booker found for this document")

    booker = booker_todo[0].allocated_to

    # Append query to child table with related field
    query = doc.append("purchase_booking_query", {
        "query_text": query_text,
        "related_field": related_field,
        "raised_by": frappe.session.user,
        "assigned_to": booker,
        "status": "Open",
        "raised_on": frappe.utils.now()
    })

    doc.save(ignore_permissions=True)

    # Create ToDo for the booker
    create_todo_for_user(
        doctype=doc.doctype,
        name=doc.name,
        assign_to=booker,
        description=f"Query Raised on {related_field}: {query_text}"
    )


    # frappe.msgprint(f"Query raised and assigned to {booker}")
    # return True

@frappe.whitelist()
def resolve_query(query_name):
    if not query_name:
        frappe.throw("Query row is required")

    # Update child row
    frappe.db.set_value("Purchase Booking Query", query_name, {
        "status": "Resolved",
        "resolved_on": frappe.utils.now()
    })

    # Close related ToDos
    query = frappe.get_doc("Purchase Booking Query", query_name)
    todos = frappe.get_all(
        "ToDo",
        filters={
            "reference_type": query.parenttype,
            "reference_name": query.parent,
            "description": ["like", f"%{query.query_text}%"],
            "status": "Open"
        },
        fields=["name"]
    )
    for t in todos:
        frappe.db.set_value("ToDo", t.name, "status", "Closed")

    return True

