document.addEventListener("DOMContentLoaded", function () {

    var form = document.getElementById("uploadForm");

    if (!form) return;

    form.addEventListener("submit", function (e) {
        e.preventDefault();

        var btn = document.getElementById("uploadBtn");
        var fileInput = document.getElementById("file");
        var loading = document.getElementById("loading");
        var loadingText = document.getElementById("loading-text");
        var errorBox = document.getElementById("error-box");
        var errorMsg = document.getElementById("error-msg");
        var resultDiv = document.getElementById("result");

        if (!fileInput.files.length) {
            showError("Please select a file.");
            return;
        }

        // Reset UI
        btn.innerText = "Processing...";
        btn.disabled = true;
        if (loading) loading.classList.remove("hidden");
        if (loadingText) loadingText.textContent = "Step 1: Uploading & checking file...";
        if (errorBox) errorBox.classList.add("hidden");
        if (resultDiv) resultDiv.classList.add("hidden");

        var formData = new FormData(form);

        fetch("/upload", {
            method: "POST",
            body: formData
        })
        .then(function (response) {
            return response.json();
        })
        .then(function (resp) {
            btn.innerText = "Upload & Extract";
            btn.disabled = false;
            if (loading) loading.classList.add("hidden");

            if (resp.error) {
                showError(resp.error);
                return;
            }

            // Show results
            if (resultDiv) resultDiv.classList.remove("hidden");
            renderResult(resp);
        })
        .catch(function (err) {
            btn.innerText = "Upload & Extract";
            btn.disabled = false;
            if (loading) loading.classList.add("hidden");
            showError("Something went wrong: " + err.message);
        });
    });

    function showError(msg) {
        var errorBox = document.getElementById("error-box");
        var errorMsg = document.getElementById("error-msg");
        if (errorBox && errorMsg) {
            errorMsg.textContent = msg;
            errorBox.classList.remove("hidden");
        }
    }

    function renderResult(resp) {
        var data = resp.data;
        var summaryInfo = document.getElementById("summary-info");
        var gstinInfo = document.getElementById("gstin-info");
        var downloadSection = document.getElementById("download-section");
        var pageTabs = document.getElementById("page-tabs");
        var pageContent = document.getElementById("page-content");

        // Summary badges
        if (summaryInfo) {
            summaryInfo.innerHTML =
                '<div class="meta-badges">' +
                '<span class="badge">File: ' + esc(data.source_file) + '</span>' +
                '<span class="badge">Type: ' + esc(data.file_type.toUpperCase()) + '</span>' +
                '<span class="badge">Pages: ' + data.total_pages + '</span>' +
                '</div>';
        }

        // GSTIN summary
        if (gstinInfo) {
            var gs = data.gstin_summary;
            if (gs.found) {
                gstinInfo.innerHTML =
                    '<div class="gstin-box gstin-found">' +
                    '<strong>GSTIN Found:</strong> ' + esc(gs.gstins.join(", ")) +
                    ' &mdash; ' + (gs.all_valid ? '<span class="gstin-valid">Valid</span>' : '<span class="gstin-invalid">Invalid format</span>') +
                    '</div>';
            } else {
                gstinInfo.innerHTML =
                    '<div class="gstin-box gstin-absent">' +
                    '<strong>GSTIN not present in invoice</strong>' +
                    '</div>';
            }
        }

        // Download buttons below result
        if (downloadSection) {
            var downloadCard = document.getElementById('download-card');
            if (downloadCard) downloadCard.style.display = 'block';
            downloadSection.innerHTML =
                '<a href="/download/' + resp.invoice_id + '/json" class="btn" download>Download JSON</a>' +
                '<a href="/download/' + resp.invoice_id + '/pdf" class="btn" download>Download PDF</a>' +
                '<a href="/invoice/' + resp.invoice_id + '" class="btn btn-secondary">View Details</a>';
        }

        // Page tabs
        if (pageTabs && pageContent && data.pages) {
            // Collect unique invoice numbers across all pages
            var invNums = [];
            for (var p = 0; p < data.pages.length; p++) {
                var pd = data.pages[p].data;
                if (pd && pd.invoice_number && invNums.indexOf(pd.invoice_number) === -1) {
                    invNums.push(pd.invoice_number);
                }
            }
            var invListEl = document.getElementById('invoice-numbers-list');
            if (invListEl && invNums.length > 1) {
                invListEl.innerHTML = '<div class="invoice-nums"><strong>Invoice No:</strong> ' +
                    invNums.map(function(n) { return '<span class="badge badge-success">' + esc(String(n)) + '</span>'; }).join(' ') +
                    '</div>';
            } else if (invListEl) {
                invListEl.innerHTML = '';
            }

            var tabsHtml = "";
            for (var i = 0; i < data.pages.length; i++) {
                tabsHtml += '<button class="page-tab' + (i === 0 ? ' active' : '') + '" data-page="' + i + '">Page ' + data.pages[i].page + '</button>';
            }
            pageTabs.innerHTML = tabsHtml;

            // Render first page
            renderPage(data.pages[0], pageContent);

            // Tab click handlers
            var tabs = pageTabs.querySelectorAll(".page-tab");
            for (var j = 0; j < tabs.length; j++) {
                tabs[j].addEventListener("click", function () {
                    var idx = parseInt(this.getAttribute("data-page"));
                    // Update active tab
                    var allTabs = pageTabs.querySelectorAll(".page-tab");
                    for (var k = 0; k < allTabs.length; k++) {
                        allTabs[k].classList.remove("active");
                    }
                    this.classList.add("active");
                    renderPage(data.pages[idx], pageContent);
                });
            }
        }
    }

    function renderPage(page, container) {
        var gsHtml = "";
        if (page.gstin.found) {
            gsHtml = '<div class="gstin-box gstin-found"><strong>GSTIN:</strong> ' +
                esc(page.gstin.gstins.join(", ")) +
                (page.gstin.valid ? ' <span class="gstin-valid">(Valid)</span>' : ' <span class="gstin-invalid">(Invalid)</span>') +
                '</div>';
        } else {
            gsHtml = '<div class="gstin-box gstin-absent">GSTIN not present in this page</div>';
        }

        var jsonData = page.data;
        var jsonStr = JSON.stringify(jsonData, null, 2);

        container.innerHTML =
            '<h3>Page ' + page.page + '</h3>' +
            gsHtml +
            '<div class="page-section">' +
            '<h4>Extracted JSON</h4>' +
            '<pre>' + esc(jsonStr) + '</pre>' +
            '</div>' +
            '<details class="page-section">' +
            '<summary>OCR Raw Text</summary>' +
            '<pre class="ocr-text">' + esc(page.ocr_text) + '</pre>' +
            '</details>';
    }

    function esc(str) {
        if (!str) return "";
        var div = document.createElement("div");
        div.appendChild(document.createTextNode(str));
        return div.innerHTML;
    }
});