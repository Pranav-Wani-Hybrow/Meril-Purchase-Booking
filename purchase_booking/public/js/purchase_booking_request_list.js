
frappe.listview_settings['Purchase Booking Request'] = {
    onload: function(listview) {
        listview.page.add_button('Bulk Upload PBR PDF', function() {
            frappe.new_doc('Bulk Upload PBR PDF');
        });
    }
};
