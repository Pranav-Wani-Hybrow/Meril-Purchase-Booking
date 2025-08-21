frappe.ui.form.on("Purchase Booking Request", {
    refresh: function(frm) {
        if (frm.doc.upload_file && !frm.is_new() && frm.doc.workflow_state === "Open") {
            frm.add_custom_button(__('Scan File'), function() {
                if (frm.is_dirty()) {
                    frappe.msgprint({
                        title: __('Save Required'),
                        message: __('Please save the document before scanning the file.'),
                        indicator: 'orange'
                    });
                    return;
                }


                frappe.show_progress(__('Processing OCR'), 0, 100);
                setTimeout(() => {
                    frappe.call({
                        method: 'purchase_booking.api.purchase_booking_request_api.send_file_to_external_api',
                        args: { docname: frm.doc.name },
                        callback: function(r) {
                            if (r.message && r.message.status === 'error') {
                                frappe.hide_progress();
                                frappe.msgprint({
                                    title: __('OCR Processing Error'),
                                    message: r.message.message,
                                    indicator: 'red'
                                });
                                return;
                            }

                            let last_modified = frm.doc.modified;
                            let poll_attempts = 0;
                            const max_attempts = 24;
                            let poll_interval = setInterval(function() {
                                poll_attempts++;
                                frappe.call({
                                    method: 'purchase_booking.api.purchase_booking_request_api.get_document_data',
                                    args: { docname: frm.doc.name },
                                    callback: function(resp) {
                                        if (resp.message && resp.message.status === 'success') {
                                            let data = resp.message.data;
                                            if (data.modified !== last_modified) {
                                                // Update fields and child table
                                                Object.keys(data).forEach(key => {
                                                    if (key !== 'purchase_booking_tax_details' && key !== 'modified' && data[key]) {
                                                        frm.set_value(key, data[key]);
                                                    }
                                                });
                                                if (data.purchase_booking_tax_details?.length > 0) {
                                                    frm.clear_table('purchase_booking_tax_details');
                                                    data.purchase_booking_tax_details.forEach(row => {
                                                        let child = frm.add_child('purchase_booking_tax_details');
                                                        child.tax_account = row.tax_account;
                                                        child.amount = row.amount;
                                                    });
                                                    frm.refresh_field('purchase_booking_tax_details');
                                                }

                                                // Reload to sync with server
                                                frm.reload_doc().then(() => {
                                                    clearInterval(poll_interval);
                                                    frappe.hide_progress();
                                                    frappe.msgprint({
                                                        title: __('OCR Processing Complete'),
                                                        message: __('OCR data has been extracted successfully .'),
                                                        indicator: 'green'
                                                    });
                                                });
                                            } else if (poll_attempts >= max_attempts) {
                                                clearInterval(poll_interval);
                                                frappe.hide_progress();
                                                frappe.msgprint({
                                                    title: __('OCR Processing Timeout'),
                                                    message: __('OCR processing took too long. Please try again.'),
                                                    indicator: 'orange'
                                                });
                                            }
                                        } else {
                                            clearInterval(poll_interval);
                                            frappe.hide_progress();
                                            frappe.msgprint({
                                                title: __('OCR Polling Error'),
                                                message: __('Failed to fetch data. Please refresh the page.'),
                                                indicator: 'red'
                                            });
                                        }
                                    },
                                    error: function() {
                                        clearInterval(poll_interval);
                                        frappe.hide_progress();
                                        frappe.msgprint({
                                            title: __('OCR Polling Error'),
                                            message: __('Failed to fetch data. Please refresh the page.'),
                                            indicator: 'red'
                                        });
                                    }
                                });
                            }, 5000);
                        },
                        error: function() {
                            frappe.hide_progress();
                            frappe.msgprint({
                                title: __('OCR Processing Error'),
                                message: __('Failed to initiate OCR. Please try again or contact support.'),
                                indicator: 'red'
                            });
                        }
                    });
                }, 500); // 500ms delay to allow progress bar to render
            }).addClass('btn-primary');
        }


        // this is query regarding code for button and raise query
           if (frm.doc.workflow_state === "Booked") {
                if (frappe.user.has_role("Booking Approver")) {   // 🔹 Role check here
                    frm.add_custom_button('Raise Query', function() {
                        frappe.prompt([
                            {
                                label: 'Query',
                                fieldname: 'query_text',
                                fieldtype: 'Small Text',
                                reqd: 1
                            },
                            {
                                label: 'Related Field',
                                fieldname: 'related_field',
                                fieldtype: 'Select',
                                options: [
                                    "Document Number",
                                    "Vendor ID",
                                    "Vendor Name",
                                    "GSTIN/UIN",
                                    "GST Category",
                                    "Invoice No",
                                    "Invoice Date",
                                    "Company Code",
                                    "Posting Date",
                                    "Period",
                                    "Amount",
                                    "Tax Amount",
                                    "Remark",
                                    "Email",
                                    "Mobile Number",
                                    "PAN",
                                    "Upload File"
                                ],
                                reqd: 1
                            }
                        ],
                        function(values) {
                            frappe.call({ 
                                method: "purchase_booking.purchase_booking_request.doctype.purchase_booking_request.purchase_booking_request.raise_query",
                                args: {
                                    docname: frm.doc.name,
                                    query_text: values.query_text,
                                    related_field: values.related_field
                                },
                                callback: function() {
                                    frm.reload_doc();
                                }
                            });
                        }, 'Raise Query');
                    });
                }
            }

            if (frm.doc.workflow_state === "Booked") {
                if (frappe.user.has_role("Booking User")) { 
                    frm.add_custom_button(__('Resolve Query'), function() {
                        let selected = frm.fields_dict["purchase_booking_query"].grid.get_selected();

                        if (!selected.length) {
                            frappe.msgprint("Please select query row first");
                            return;
                        }

                        // get row details
                        let row = frm.fields_dict["purchase_booking_query"].grid.grid_rows_by_docname[selected[0]].doc;

                        // validation: only allow if status is Open
                        if (row.status !== "Open") {
                            frappe.msgprint("Please select an Open query only");
                            return;
                        }

                        frappe.call({
                            method: "purchase_booking.purchase_booking_request.doctype.purchase_booking_request.purchase_booking_request.resolve_query",
                            args: {
                                query_name: row.name   // pass row.name, not idx
                            },
                            callback: function(r) {
                                if (!r.exc) {
                                    frappe.msgprint("Query Resolved Successfully");
                                    frm.reload_doc();
                                }
                            }
                        });
                    });
                }
            }


    },


    upload_file: function(frm) {
        if (frm.doc.upload_file) show_preview(frm);
    },

    posting_date: function(frm) {
        if (frm.doc.posting_date) {
            frm.set_value('period', calculatePeriod(frm.doc.posting_date));
        }
    },

    onload: function(frm) {
        // Show preview if file exists
        if (frm.doc.upload_file) show_preview(frm);

        // Set period if posting date exists
        if (frm.doc.posting_date) {
            frm.set_value('period', calculatePeriod(frm.doc.posting_date));
        }
    }
});


function calculatePeriod(postingDateStr) {
    const postingDate = new Date(postingDateStr);
    const month = postingDate.getMonth(); // JS months are 0-based
    let period;

    if (month >= 4) {
        period = month - 4 + 1;
    } else {
        period = month + 8;
    }

    return period;
}

// use this function if you want single preview only 

// function show_preview(frm) {
//     const file_url = frm.doc.upload_file;
//     if (!file_url) {
//         frm.fields_dict.preview_html.$wrapper.html('');
//         return;
//     }

//     const lower_url = file_url.toLowerCase();
//     frm.fields_dict.preview_html.$wrapper.html(
//         lower_url.endsWith('.pdf') 
//             ? `<iframe src="${file_url}" width="100%" height="700px" style="border:none;"></iframe>` 
//             : lower_url.match(/\.(jpg|jpeg|png|gif|webp)$/) 
//                 ? `<img src="${file_url}" width="100%" style="max-height:600px;">` 
//                 : `<p>Preview not available for this file type.</p>`
//     );
// }

// this is used for duplicate preview 

function show_preview(frm) {
    const file_url = frm.doc.upload_file;

    if (!file_url) {
        frm.fields_dict.preview_html.$wrapper.html('');
        frm.fields_dict.custom_file_preview.$wrapper.html('');
        return;
    }

    const lower_url = file_url.toLowerCase();
    let htmlContent;

    if (lower_url.endsWith('.pdf')) {
        htmlContent = `<iframe src="${file_url}" width="100%" height="700px" style="border:none;"></iframe>`;
    } else if (/\.(jpg|jpeg|png|gif|webp)$/.test(lower_url)) {
        htmlContent = `<img src="${file_url}" width="100%" style="max-height:600px;">`;
    } else {
        htmlContent = `<p>Preview not available for this file type.</p>`;
    }

    // Set HTML for both fields
    frm.fields_dict.preview_html.$wrapper.html(htmlContent);
    frm.fields_dict.custom_file_preview.$wrapper.html(htmlContent);
}










// Uncomment this below code if you want to use the automated OCR functionality



// frappe.ui.form.on("Purchase Booking Request", {
//     refresh: function(frm) {
//         if (frm.doc.upload_file && !frm.is_new()) {
//             frm.add_custom_button(__('Scan File'), function() {
//                 if (frm.is_dirty()) {
//                     frappe.msgprint({
//                         title: __('Save Required'),
//                         message: __('Please save the document before scanning the file.'),
//                         indicator: 'orange'
//                     });
//                     return;
//                 }
//                 trigger_ocr_scan(frm); // 🔁 Extracted logic
//             }).addClass('btn-primary');
//         }
//     },

//     upload_file: function(frm) {
//         show_preview(frm);

//         if (frm.doc.upload_file) {
//             // ⏳ Wait for Frappe's internal auto-save to finish
//             setTimeout(() => {
//                 if (!frm.is_new()) {
//                     trigger_ocr_scan(frm);
//                 } else {
//                     // Fallback in case auto-save didn’t happen
//                     frm.save().then(() => {
//                         trigger_ocr_scan(frm);
//                     });
//                 }
//             }, 1500); // 1.5s delay is safe for auto-save
//         }
//     },

//     onload: function(frm) {
//         if (frm.doc.upload_file) show_preview(frm);
//     }
// });

// function show_preview(frm) {
//     const file_url = frm.doc.upload_file;
//     if (!file_url) {
//         frm.fields_dict.preview_html.$wrapper.html('');
//         return;
//     }

//     const lower_url = file_url.toLowerCase();
//     frm.fields_dict.preview_html.$wrapper.html(
//         lower_url.endsWith('.pdf') ? `<iframe src="${file_url}" width="100%" height="400px" style="border:none;"></iframe>` :
//         lower_url.match(/\.(jpg|jpeg|png|gif|webp)$/) ? `<img src="${file_url}" width="100%" style="max-height:400px;">` :
//         `<p>Preview not available for this file type.</p>`
//     );
// }

// function trigger_ocr_scan(frm) {
//     frappe.show_progress(__('Processing OCR'), 0, 100);

//     setTimeout(() => {
//         frappe.call({
//             method: 'purchase_booking.api.purchase_booking_request_api.send_file_to_external_api',
//             args: { docname: frm.doc.name },
//             callback: function(r) {
//                 if (r.message && r.message.status === 'error') {
//                     frappe.hide_progress();
//                     frappe.msgprint({
//                         title: __('OCR Processing Error'),
//                         message: r.message.message,
//                         indicator: 'red'
//                     });
//                     return;
//                 }

//                 let last_modified = frm.doc.modified;
//                 let poll_attempts = 0;
//                 const max_attempts = 24;

//                 let poll_interval = setInterval(() => {
//                     poll_attempts++;
//                     frappe.call({
//                         method: 'purchase_booking.api.purchase_booking_request_api.get_document_data',
//                         args: { docname: frm.doc.name },
//                         callback: function(resp) {
//                             if (resp.message && resp.message.status === 'success') {
//                                 let data = resp.message.data;
//                                 if (data.modified !== last_modified) {
//                                     Object.keys(data).forEach(key => {
//                                         if (key !== 'purchase_booking_tax_details' && key !== 'modified' && data[key]) {
//                                             frm.set_value(key, data[key]);
//                                         }
//                                     });

//                                     if (data.purchase_booking_tax_details?.length > 0) {
//                                         frm.clear_table('purchase_booking_tax_details');
//                                         data.purchase_booking_tax_details.forEach(row => {
//                                             let child = frm.add_child('purchase_booking_tax_details');
//                                             child.tax_account = row.tax_account;
//                                             child.amount = row.amount;
//                                         });
//                                         frm.refresh_field('purchase_booking_tax_details');
//                                     }

//                                     frm.reload_doc().then(() => {
//                                         clearInterval(poll_interval);
//                                         frappe.hide_progress();
//                                         frappe.msgprint({
//                                             title: __('OCR Processing Complete'),
//                                             message: __('OCR data has been extracted successfully.'),
//                                             indicator: 'green'
//                                         });
//                                     });
//                                 } else if (poll_attempts >= max_attempts) {
//                                     clearInterval(poll_interval);
//                                     frappe.hide_progress();
//                                     frappe.msgprint({
//                                         title: __('OCR Processing Timeout'),
//                                         message: __('OCR processing took too long. Please try again.'),
//                                         indicator: 'orange'
//                                     });
//                                 }
//                             } else {
//                                 clearInterval(poll_interval);
//                                 frappe.hide_progress();
//                                 frappe.msgprint({
//                                     title: __('OCR Polling Error'),
//                                     message: __('Failed to fetch data. Please refresh the page.'),
//                                     indicator: 'red'
//                                 });
//                             }
//                         },
//                         error: function() {
//                             clearInterval(poll_interval);
//                             frappe.hide_progress();
//                             frappe.msgprint({
//                                 title: __('OCR Polling Error'),
//                                 message: __('Failed to fetch data. Please refresh the page.'),
//                                 indicator: 'red'
//                             });
//                         }
//                     });
//                 }, 5000);
//             },
//             error: function() {
//                 frappe.hide_progress();
//                 frappe.msgprint({
//                     title: __('OCR Processing Error'),
//                     message: __('Failed to initiate OCR. Please try again or contact support.'),
//                     indicator: 'red'
//                 });
//             }
//         });
//     }, 500); // Small delay to let progress bar render
// }
