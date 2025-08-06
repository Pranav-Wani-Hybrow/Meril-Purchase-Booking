
frappe.listview_settings['Purchase Booking Request'] = {
    onload: function(listview) {
        listview.page.add_button('Bulk Upload PBR PDF', function() {
            frappe.new_doc('Bulk Upload PBR PDF');
        });
    }
};

// frappe.listview_settings['Purchase Booking Request'] = {
//     onload: function(listview) {
//         listview.page.add_inner_button(__('Sync from Zoho Drive'), function() {
//             frappe.call({
//                 method: "purchase_booking.api.sync_zoho_folder.sync_from_zoho_drive",
//                 callback: function(r) {
//                     console.log("Server response:", r); // Debug log
//                     if (r.message === "Sync complete") {
//                         frappe.msgprint(__("Zoho Drive sync completed successfully"));
//                         listview.refresh();
//                     } else if (r.message === "No files to sync") {
//                         frappe.msgprint(__("No new files found in Zoho WorkDrive."));
//                     } else if (r.message.includes("authenticate")) {
//                         frappe.confirm(
//                             __("Authentication required. Redirect to Zoho for authorization?"),
//                             function() {
//                                 frappe.call({
//                                     method: "purchase_booking.api.sync_zoho_folder.get_auth_url",
//                                     callback: function(auth_r) {
//                                         console.log("Auth URL:", auth_r.message); // Debug log
//                                         window.open(auth_r.message);
//                                     }
//                                 });
//                             }
//                         );
//                     } else {
//                         frappe.msgprint(__("Sync failed: {0}").format(r.message));
//                     }
//                 }
//             });
//         });
//     }
// };