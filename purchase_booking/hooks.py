app_name = "purchase_booking"
app_title = "Purchase Booking Request"
app_publisher = "hybrowlabs"
app_description = "Purchase Booking request"
app_email = "contact@hybrolabs.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "purchase_booking",
# 		"logo": "/assets/purchase_booking/logo.png",
# 		"title": "Purchase Booking Request",
# 		"route": "/purchase_booking",
# 		"has_permission": "purchase_booking.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/purchase_booking/css/purchase_booking.css"
# app_include_js = "/assets/purchase_booking/js/purchase_booking.js"

# include js, css files in header of web template
# web_include_css = "/assets/purchase_booking/css/purchase_booking.css"
# web_include_js = "/assets/purchase_booking/js/purchase_booking.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "purchase_booking/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"Purchase Booking Request": "public/js/purchase_booking_request_list.js"}
doctype_list_js = {
    "Purchase Booking Request": "public/js/purchase_booking_request_list.js"
}

# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "purchase_booking/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "purchase_booking.utils.jinja_methods",
# 	"filters": "purchase_booking.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "purchase_booking.install.before_install"
# after_install = "purchase_booking.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "purchase_booking.uninstall.before_uninstall"
# after_uninstall = "purchase_booking.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "purchase_booking.utils.before_app_install"
# after_app_install = "purchase_booking.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "purchase_booking.utils.before_app_uninstall"
# after_app_uninstall = "purchase_booking.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "purchase_booking.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

doc_events = {
    "Communication": {
        "on_update": "purchase_booking.api.communication_events.on_communication_update"
    }
}

fixtures = ["Workflow", "Email Account", "Email Domain"]


# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"purchase_booking.tasks.all"
# 	],
# 	"daily": [
# 		"purchase_booking.tasks.daily"
# 	],
# 	"hourly": [
# 		"purchase_booking.tasks.hourly"
# 	],
# 	"weekly": [
# 		"purchase_booking.tasks.weekly"
# 	],
# 	"monthly": [
# 		"purchase_booking.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "purchase_booking.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "purchase_booking.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "purchase_booking.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["purchase_booking.utils.before_request"]
# after_request = ["purchase_booking.utils.after_request"]

# Job Events
# ----------
# before_job = ["purchase_booking.utils.before_job"]
# after_job = ["purchase_booking.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"purchase_booking.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

