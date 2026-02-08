/* PL/SQL to Databricks Converter — Frontend Logic */

(function () {
    "use strict";

    // DOM elements
    const dropZone = document.getElementById("drop-zone");
    const fileInput = document.getElementById("file-input");
    const fileList = document.getElementById("file-list");
    const convertBtn = document.getElementById("convert-btn");
    const progressSection = document.getElementById("progress-section");
    const errorBanner = document.getElementById("error-banner");
    const resultsSection = document.getElementById("results-section");
    const fileTabs = document.getElementById("file-tabs");
    const fileMeta = document.getElementById("file-meta");
    const codeDisplay = document.getElementById("code-display");
    const downloadAllBtn = document.getElementById("download-all-btn");
    const reportContainer = document.getElementById("report-container");

    let selectedFiles = [];
    let conversionResult = null;

    // --- File upload handling ---

    dropZone.addEventListener("click", () => fileInput.click());

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("drag-over");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("drag-over");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("drag-over");
        addFiles(e.dataTransfer.files);
    });

    fileInput.addEventListener("change", () => {
        addFiles(fileInput.files);
        fileInput.value = "";
    });

    function addFiles(fileListObj) {
        for (const f of fileListObj) {
            const ext = f.name.substring(f.name.lastIndexOf(".")).toLowerCase();
            if ([".sql", ".prc", ".fnc", ".pks", ".pkb", ".trg"].includes(ext)) {
                if (!selectedFiles.some((sf) => sf.name === f.name)) {
                    selectedFiles.push(f);
                }
            }
        }
        renderFileList();
    }

    function removeFile(index) {
        selectedFiles.splice(index, 1);
        renderFileList();
    }

    function renderFileList() {
        if (selectedFiles.length === 0) {
            fileList.hidden = true;
            convertBtn.disabled = true;
            return;
        }
        fileList.hidden = false;
        convertBtn.disabled = false;
        fileList.innerHTML = selectedFiles
            .map(
                (f, i) =>
                    `<span class="file-chip">${escapeHtml(f.name)}<button onclick="window.__removeFile(${i})" title="Remove">&times;</button></span>`
            )
            .join("");
    }

    // Expose removeFile globally for inline onclick
    window.__removeFile = removeFile;

    // --- Conversion ---

    convertBtn.addEventListener("click", runConversion);

    async function runConversion() {
        hideError();
        resultsSection.hidden = true;
        progressSection.hidden = false;
        convertBtn.disabled = true;

        const formData = new FormData();
        for (const f of selectedFiles) {
            formData.append("files[]", f);
        }
        formData.append("output_format", document.getElementById("output-format").value);
        formData.append("catalog_name", document.getElementById("catalog-name").value);
        formData.append("schema_name", document.getElementById("schema-name").value);

        try {
            const resp = await fetch("/api/convert", { method: "POST", body: formData });
            const data = await resp.json();

            if (!resp.ok) {
                showError(data.error || "Conversion failed");
                return;
            }

            conversionResult = data;
            renderResults(data);
        } catch (err) {
            showError("Network error: " + err.message);
        } finally {
            progressSection.hidden = true;
            convertBtn.disabled = selectedFiles.length === 0;
        }
    }

    // --- Results rendering ---

    function renderResults(data) {
        const { files, summary, report_html, job_id } = data;

        // Summary
        document.getElementById("stat-total").textContent = summary.total_files;
        document.getElementById("stat-success").textContent = summary.successful;
        document.getElementById("stat-failed").textContent = summary.failed;
        document.getElementById("stat-confidence").textContent =
            Math.round(summary.avg_confidence * 100) + "%";

        // Download all
        downloadAllBtn.onclick = () => {
            window.location.href = "/api/download/" + job_id;
        };

        // Tabs
        fileTabs.innerHTML = "";
        files.forEach((f, i) => {
            const btn = document.createElement("button");
            btn.className = "tab-btn" + (i === 0 ? " active" : "");
            btn.textContent = f.name;
            btn.addEventListener("click", () => selectTab(i));
            fileTabs.appendChild(btn);
        });

        // Show first file
        if (files.length > 0) {
            showFile(files[0]);
        }

        // Report
        const iframe = document.createElement("iframe");
        iframe.srcdoc = report_html;
        reportContainer.innerHTML = "";
        reportContainer.appendChild(iframe);

        resultsSection.hidden = false;
    }

    function selectTab(index) {
        const tabs = fileTabs.querySelectorAll(".tab-btn");
        tabs.forEach((t, i) => t.classList.toggle("active", i === index));
        showFile(conversionResult.files[index]);
    }

    function showFile(file) {
        // Meta: confidence badge + warnings
        const level = confidenceLevel(file.confidence);
        let html = `<span class="badge badge-${level}">${Math.round(file.confidence * 100)}% ${level.toUpperCase()}</span>`;
        html += `<span>${escapeHtml(file.source_type)}</span>`;

        // Download single file button
        if (file.code) {
            html += `<button class="download-file-btn" onclick="window.__downloadFile('${escapeHtml(file.output_filename || file.name)}')">Download file</button>`;
        }

        fileMeta.innerHTML = html;

        // Warnings
        if (file.warnings && file.warnings.length > 0) {
            fileMeta.innerHTML +=
                '<ul class="warning-list">' +
                file.warnings.map((w) => `<li>${escapeHtml(w)}</li>`).join("") +
                "</ul>";
        }

        // Errors
        if (file.errors && file.errors.length > 0) {
            fileMeta.innerHTML +=
                '<ul class="warning-list error-list">' +
                file.errors.map((e) => `<li>${escapeHtml(e)}</li>`).join("") +
                "</ul>";
        }

        // Code display
        if (file.code) {
            const lines = file.code.split("\n");
            codeDisplay.innerHTML = lines
                .map((line, i) => `<span class="line-num">${i + 1}</span>${escapeHtml(line)}`)
                .join("\n");
        } else {
            codeDisplay.textContent = "(no output generated)";
        }
    }

    window.__downloadFile = function (filename) {
        if (!conversionResult) return;
        const file = conversionResult.files.find(
            (f) => (f.output_filename || f.name) === filename
        );
        if (!file || !file.code) return;

        const blob = new Blob([file.code], { type: "text/plain" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    };

    // --- Helpers ---

    function confidenceLevel(score) {
        if (score >= 0.9) return "high";
        if (score >= 0.7) return "medium";
        if (score >= 0.5) return "low";
        if (score >= 0.3) return "manual";
        return "unsupported";
    }

    function showError(msg) {
        errorBanner.textContent = msg;
        errorBanner.hidden = false;
    }

    function hideError() {
        errorBanner.hidden = true;
    }

    function escapeHtml(str) {
        const el = document.createElement("span");
        el.textContent = str;
        return el.innerHTML;
    }
})();
