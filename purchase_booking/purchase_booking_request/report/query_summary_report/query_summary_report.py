# Copyright (c) 2025, hybrowlabs and contributors
# For license information, please see license.txt

# purchase_booking/purchase_booking/report/query_tracking/query_tracking.py
import frappe

def execute(filters=None):
    columns = [
        {"label": "Company", "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 180},
        {"label": "Raised By", "fieldname": "raised_by", "fieldtype": "Link", "options": "User", "width": 150},
        {"label": "Assigned To", "fieldname": "assigned_to", "fieldtype": "Data", "width": 150},
        {"label": "Related Field", "fieldname": "related_field", "fieldtype": "Data", "width": 150},
        {"label": "Status", "fieldname": "status", "fieldtype": "Data", "width": 100},
        {"label": "Raised On", "fieldname": "raised_on", "fieldtype": "Datetime", "width": 150},
        {"label": "Resolved On", "fieldname": "resolved_on", "fieldtype": "Datetime", "width": 150}
    ]

    conditions = ""
    if filters.get("company"):
        conditions += f" and pr.company = '{filters.get('company')}'"
    if filters.get("from_date") and filters.get("to_date"):
        conditions += f" and date(q.raised_on) between '{filters.get('from_date')}' and '{filters.get('to_date')}'"
    if filters.get("status"):   # 👈 status filter
        conditions += f" and q.status = '{filters.get('status')}'"

    data = frappe.db.sql(f"""
        SELECT
            pr.company,
            q.raised_by,
            q.assigned_to,
            q.related_field,
            q.status,
            q.raised_on,
            q.resolved_on
        FROM `tabPurchase Booking Query` q
        JOIN `tabPurchase Booking Request` pr ON q.parent = pr.name
        WHERE 1=1 {conditions}
        ORDER BY q.raised_on DESC
    """, as_dict=True)

    return columns, data

