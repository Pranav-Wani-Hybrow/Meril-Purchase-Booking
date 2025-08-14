frappe.ui.form.on('Bulk Upload PBR PDF', {
    zip_file: function(frm) {
        if (!frm.doc.zip_file) {
            frm.clear_table("upload_file");
            frm.refresh_field("upload_file");
        }
        if (frm.doc.zip_file) {
            frm.save().then(() => {
                frappe.call({
                    method: 'purchase_booking.api.bulk_upload_pbr_pdf.extract_zip_and_load_pdfs',
                    args: {
                        docname: frm.doc.name
                    },
                    callback: function(r) {
                        console.log('Extraction response:', r);
                        if (r.message && r.message.status === "success") {
                            frappe.msgprint("The PDF has been extracted successfully.");
                            frm.reload_doc();
                        } else {
                            frappe.msgprint("Extraction failed.");
                        }
                    },
                    error: function() {
                        frappe.msgprint("Error during ZIP extraction.");
                    }
                });
            });
        }
    },

    refresh: function(frm) {
        frm.clear_custom_buttons();

        if (frm.doc.is_proceed === 0 && frm.doc.zip_file && frm.doc.upload_file && frm.doc.upload_file.length > 0 && frm.doc.company && frm.doc.year) {
            frm.add_custom_button('Proceed', () => {
                frappe.call({
                    method: 'purchase_booking.api.bulk_upload_pbr_pdf.create_pbr_entries',
                    args: {
                        docname: frm.doc.name
                    },
                    callback: function(r) {
                        if (r.message === "success") {
                            frm.reload_doc().then(() => {
                            frappe.msgprint("Purchase Booking Entries created successfully.");
                        });
                    } else {
                        frappe.msgprint(r.message || "Something went wrong.");
                    }
                }
                });
            });
        }
    }
});
