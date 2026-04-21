// DOM Elements
const dragDropZone = document.getElementById('dragDropZone');
const fileInput = document.getElementById('fileInput');
const filePreview = document.getElementById('filePreview');
const uploadActions = document.getElementById('uploadActions');
const uploadBtn = document.getElementById('uploadBtn');
const changeFileBtn = document.getElementById('changeFileBtn');
const removeFileBtn = document.getElementById('removeFile');
const processingSection = document.getElementById('processingSection');
const errorSection = document.getElementById('errorSection');
const resultSection = document.getElementById('resultSection');
const retryBtn = document.getElementById('retryBtn');
const uploadAnotherBtn = document.getElementById('uploadAnotherBtn');
const downloadJSONBtn = document.getElementById('downloadJSON');
const downloadPDFBtn = document.getElementById('downloadPDF');

let selectedFile = null;
let lastResponse = null;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    initializeDragDrop();
    initializeClickHandler();
    initializeButtonListeners();
});

// Drag and Drop
function initializeDragDrop() {
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dragDropZone.addEventListener(eventName, preventDefaults);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dragDropZone.addEventListener(eventName, () => {
            dragDropZone.classList.add('dragover');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dragDropZone.addEventListener(eventName, () => {
            dragDropZone.classList.remove('dragover');
        });
    });

    dragDropZone.addEventListener('drop', (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelect(files[0]);
        }
    });
}

// Click to browse
function initializeClickHandler() {
    dragDropZone.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });
}

// Handle file selection
function handleFileSelect(file) {
    // Validate file type
    const allowedTypes = ['application/pdf', 'image/png', 'image/jpeg', 'image/tiff', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/msword', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/vnd.ms-excel'];
    
    if (!allowedTypes.includes(file.type) && !['pdf', 'png', 'jpg', 'jpeg', 'tiff', 'docx', 'doc', 'xlsx', 'xls'].some(ext => file.name.toLowerCase().endsWith(ext))) {
        showError('File type not supported. Please upload PDF, PNG, JPG, TIFF, DOCX, or XLSX.');
        return;
    }

    selectedFile = file;
    
    // Update UI
    dragDropZone.style.display = 'none';
    filePreview.style.display = 'block';
    uploadActions.style.display = 'flex';
    
    // Update preview
    document.getElementById('previewName').textContent = file.name;
    const sizeMB = (file.size / 1024 / 1024).toFixed(2);
    document.getElementById('previewSize').textContent = sizeMB < 1 ? (file.size / 1024).toFixed(2) + ' KB' : sizeMB + ' MB';
}

// Initialize button listeners
function initializeButtonListeners() {
    uploadBtn.addEventListener('click', uploadFile);
    changeFileBtn.addEventListener('click', resetForm);
    removeFileBtn.addEventListener('click', resetForm);
    retryBtn.addEventListener('click', () => {
        errorSection.style.display = 'none';
        resetForm();
    });
    uploadAnotherBtn.addEventListener('click', () => {
        resultSection.style.display = 'none';
        resetForm();
    });
    downloadJSONBtn.addEventListener('click', downloadJSON);
    downloadPDFBtn.addEventListener('click', downloadPDF);
}

// Upload file
async function uploadFile() {
    if (!selectedFile) return;

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('export_format', 'json');

    showProcessing('Processing your invoice...');

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        const responseData = await response.json();

        if (!response.ok || responseData.error) {
            throw new Error(responseData.error || 'Upload failed');
        }

        lastResponse = responseData;
        showResults(responseData.data, responseData.invoice_id);
    } catch (error) {
        processingSection.style.display = 'none';
        showError(error.message || 'An error occurred while processing your file.');
    }
}

// Show processing
function showProcessing(message) {
    document.getElementById('processingText').textContent = message;
    processingSection.style.display = 'flex';
}

// Show error
function showError(message) {
    processingSection.style.display = 'none';
    document.getElementById('errorMessage').textContent = message || 'An error occurred. Please try again.';
    errorSection.style.display = 'flex';
}

// Show results
function showResults(data, invoiceId) {
    processingSection.style.display = 'none';
    resultSection.style.display = 'block';

    const resultData = document.getElementById('resultData');
    let html = '';

    // Show summary
    html += `
        <div style="margin-bottom: 2rem; padding: 1.5rem; background: hsl(var(--secondary)); border-radius: 1rem; border: 1px solid hsl(var(--border));">
            <h3 style="margin-bottom: 1rem; color: hsl(var(--primary));">📄 Summary</h3>
            <p><strong>File:</strong> ${escapeHtml(data.source_file || 'Unknown')}</p>
            <p><strong>Type:</strong> ${escapeHtml((data.file_type || 'Unknown').toUpperCase())}</p>
            <p><strong>Pages:</strong> ${data.total_pages || 0}</p>
    `;
    
    if (data.gstin_summary) {
        html += `
            <p><strong>GSTIN Found:</strong> ${data.gstin_summary.found ? '✅ Yes' : '❌ No'}</p>
            ${data.gstin_summary.gstins && data.gstin_summary.gstins.length > 0 ? 
                `<p><strong>GSTINs:</strong> ${data.gstin_summary.gstins.map(escapeHtml).join(', ')}</p>` : ''}
        `;
    }
    html += `</div>`;

    // Show pages - ALL INFO STATIC, NO TABS
    if (data.pages && data.pages.length > 0) {
        data.pages.forEach((page, index) => {
            html += `
                <div style="margin-bottom: 2rem; padding: 1.5rem; background: hsl(var(--secondary)); border-radius: 1rem; border: 1px solid hsl(var(--border));">
                    <h3 style="margin-bottom: 1rem; color: hsl(var(--primary));">📃 Page ${page.page}</h3>
                    
                    ${page.gstin && page.gstin.gstins && page.gstin.gstins.length > 0 ? `
                        <div style="margin-bottom: 1.5rem; padding: 1rem; background: hsl(var(--muted) / 0.6); border-left: 4px solid hsl(var(--primary)); border-radius: 0.5rem;">
                            <h4 style="margin-bottom: 0.5rem; color: hsl(var(--primary));">🏢 GSTIN Detected:</h4>
                            <p style="margin: 0; font-weight: 600;">${page.gstin.gstins.map(escapeHtml).join(', ')}</p>
                            <p style="margin: 0.5rem 0 0 0; font-size: 0.9rem; color: hsl(var(--muted-foreground));">${page.gstin.valid ? '✅ Valid Format' : '⚠️ Invalid Format'}</p>
                        </div>
                    ` : ''}
                    
                    <div style="margin-bottom: 1.5rem;">
                        <h4 style="margin-bottom: 0.75rem; color: hsl(var(--foreground)); font-weight: 600;">📝 OCR Extracted Text:</h4>
                        <div style="background: hsl(var(--background)); padding: 1.25rem; border-radius: 0.75rem; border: 1px solid hsl(var(--border)); white-space: pre-wrap; word-wrap: break-word; font-size: 0.95rem; line-height: 1.6; font-family: 'Courier New', monospace;">
                            ${escapeHtml(page.ocr_text || 'No text extracted')}
                        </div>
                    </div>
                    
                    ${page.data && Object.keys(page.data).length > 0 ? `
                        <div>
                            <h4 style="margin-bottom: 0.75rem; color: hsl(var(--foreground)); font-weight: 600;">💾 Extracted JSON Data:</h4>
                            <pre style="background: hsl(var(--background)); padding: 1.25rem; border-radius: 0.75rem; border: 1px solid hsl(var(--border)); overflow-x: auto; font-size: 0.9rem; line-height: 1.5; margin: 0;">${escapeHtml(JSON.stringify(page.data, null, 2))}</pre>
                        </div>
                    ` : ''}
                </div>
            `;
        });
    } else {
        html += '<p style="text-align: center; color: hsl(var(--muted-foreground)); padding: 2rem;">No pages found</p>';
    }

    resultData.innerHTML = html;

    // Smooth scroll to results
    setTimeout(() => {
        resultSection.scrollIntoView({ behavior: 'smooth' });
    }, 100);
}

// Helper function to escape HTML
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
}

// Reset form
function resetForm() {
    selectedFile = null;
    fileInput.value = '';
    dragDropZone.style.display = 'block';
    filePreview.style.display = 'none';
    uploadActions.style.display = 'none';
    errorSection.style.display = 'none';
    resultSection.style.display = 'none';
    processingSection.style.display = 'none';
}

// Download JSON
function downloadJSON() {
    if (!lastResponse || !lastResponse.data) return;
    
    const dataStr = JSON.stringify(lastResponse.data, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `invoice-${lastResponse.invoice_id || Date.now()}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
}

// Download PDF
async function downloadPDF() {
    if (!lastResponse || !lastResponse.invoice_id) return;

    showProcessing('Generating PDF...');
    
    try {
        const response = await fetch(`/download/${lastResponse.invoice_id}/pdf`);

        if (!response.ok) {
            throw new Error('Failed to generate PDF');
        }

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `invoice-${lastResponse.invoice_id}.pdf`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);

        processingSection.style.display = 'none';
    } catch (error) {
        showError('Failed to download PDF: ' + error.message);
    }
}
