document.addEventListener("DOMContentLoaded", () => {
    const dropZone = document.getElementById("dropZone");
    const fileInput = document.getElementById("fileInput");
    const uploadPanel = document.getElementById("uploadPanel");
    const resultPanel = document.getElementById("resultPanel");
    const uploadProgress = document.getElementById("uploadProgress");
    const progressFill = document.getElementById("progressFill");
    const downloadLink = document.getElementById("downloadLink");
    const copyBtn = document.getElementById("copyBtn");
    const uploadNewBtn = document.getElementById("uploadNewBtn");
    const qrcodeContainer = document.getElementById("qrcode");

    let qrcode = null;

    // ----- Drag & Drop Handlers -----
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add("dragover");
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove("dragover");
        }, false);
    });

    dropZone.addEventListener("drop", (e) => {
        const files = e.dataTransfer.files;
        if (files.length > 0) handleUpload(files);
    });

    // Make the entire dropzone clickable
    dropZone.addEventListener("click", () => {
        fileInput.click();
    });

    fileInput.addEventListener("change", (e) => {
        const files = e.target.files;
        if (files.length > 0) handleUpload(files);
    });

    // ----- Upload Logic -----
    function handleUpload(files) {
        // UI shifts
        dropZone.classList.add("hidden");
        uploadProgress.classList.remove("hidden");
        
        const formData = new FormData();
        for (let i = 0; i < files.length; i++) {
            formData.append("files", files[i]);
        }

        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/upload", true);

        // Upload progress
        xhr.upload.onprogress = (e) => {
            if (e.lengthComputable) {
                const percentComplete = (e.loaded / e.total) * 100;
                progressFill.style.width = percentComplete + "%";
            }
        };

        xhr.onload = () => {
            if (xhr.status === 200) {
                const response = JSON.parse(xhr.responseText);
                // Artificial delay to show off 100% state briefly
                setTimeout(() => showResult(response.file_id), 600);
            } else {
                alert("Upload failed. Please try again.");
                resetUI();
            }
        };

        xhr.onerror = () => {
            alert("Upload failed. Check your connection.");
            resetUI();
        };

        xhr.send(formData);
    }

    // ----- Result Presentation -----
    async function showResult(fileId) {
        uploadPanel.classList.add("hidden");
        resultPanel.classList.remove("hidden");

        // Prefer public ngrok URL (internet) → LAN IP → localhost
        let baseUrl = window.location.origin;
        try {
            const infoRes = await fetch("/server-info");
            const info = await infoRes.json();
            if (info.public_url) {
                baseUrl = info.public_url;  // Public internet URL via ngrok
            } else if (info.ip && info.ip !== "127.0.0.1") {
                baseUrl = `http://${info.ip}:${info.port}`;  // LAN URL
            }
        } catch (_) {
            // Falls back to window.location.origin
        }

        const dlUrl = `${baseUrl}/download/${fileId}`;
        downloadLink.value = dlUrl;

        // Generate QR Code
        qrcodeContainer.innerHTML = ""; // Clear existing
        qrcode = new QRCode(qrcodeContainer, {
            text: dlUrl,
            width: 200,
            height: 200,
            colorDark : "#0a0a0f",
            colorLight : "#ffffff",
            correctLevel : QRCode.CorrectLevel.H
        });
    }

    // ----- Reset Flow -----
    function resetUI() {
        resultPanel.classList.add("hidden");
        uploadPanel.classList.remove("hidden");
        dropZone.classList.remove("hidden");
        uploadProgress.classList.add("hidden");
        
        fileInput.value = "";
        progressFill.style.width = "0%";
    }

    // ----- Copy Button -----
    copyBtn.addEventListener("click", (e) => {
        e.preventDefault();
        downloadLink.select();
        downloadLink.setSelectionRange(0, 99999); // Mobile compat
        
        try {
            document.execCommand("copy");
            copyBtn.textContent = "Copied!";
            copyBtn.style.background = "var(--secondary)";
            setTimeout(() => {
                copyBtn.textContent = "Copy";
                copyBtn.style.background = "";
            }, 2000);
        } catch (err) {
            console.error('Failed to copy text: ', err);
        }
    });

    uploadNewBtn.addEventListener("click", (e) => {
        e.preventDefault();
        resetUI();
    });
});
