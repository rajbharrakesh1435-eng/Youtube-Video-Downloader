async function analyzeVideo() {
    const urlInput = document.getElementById('video-url');
    const url = urlInput.value.trim();
    if (!url) {
        alert("Please paste a valid YouTube URL.");
        return;
    }

    const btnText = document.getElementById('btn-text');
    const loader = document.getElementById('loader');
    const results = document.getElementById('results');

    // UI state: Loading
    btnText.innerText = 'Analyzing...';
    loader.style.display = 'block';
    results.style.display = 'none';

    try {
        console.log("Starting analysis for:", url);
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || "Analysis failed");
        }

        const data = await response.json();
        console.log("Analysis data received:", data);
        renderResults(data, url);

    } catch (err) {
        console.error("Analysis error:", err);
        alert("Sorry, we couldn't load this video. " + err.message);
    } finally {
        btnText.innerText = 'Download';
        loader.style.display = 'none';
    }
}

function renderResults(data, originalUrl) {
    const results = document.getElementById('results');

    results.innerHTML = `
        <div class="video-preview">
            <img src="${data.thumbnail}" alt="thumbnail" id="preview-thumb">
            <div class="video-meta-info">
                <p>Ready for Download</p>
                <h2>${data.title}</h2>
                <div style="display: flex; gap: 1rem; align-items: center; margin-top: 0.5rem;">
                    <span style="color: var(--text-muted); font-size: 0.9rem;">Author: ${data.author}</span>
                    <a href="${data.thumbnail}" download="${data.title}_thumbnail.jpg" target="_blank" class="btn-thumb-dl" style="text-decoration: none; color: var(--primary); font-weight: 700; font-size: 0.8rem; border: 1px solid var(--primary); padding: 4px 8px; border-radius: 4px;">Download HD Thumbnail</a>
                </div>
            </div>
        </div>
        
        <div class="stream-grid">
            ${data.streams.map(s => `
                <div class="stream-card">
                    <div class="stream-info-tag">
                        <span class="res-label">${s.resolution}</span>
                        <span class="size-label">${s.type.includes('audio') ? 'MP3' : 'MP4'} • ${s.filesize} MB</span>
                    </div>
                    <button class="btn-download" onclick="downloadWithProgress('${encodeURIComponent(originalUrl)}', '${s.itag}', '${s.resolution}')">Download</button>
                </div>
            `).join('')}
        </div>
    `;

    results.style.display = 'block';

    // Smooth scroll to results
    results.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

let downloadController;

async function downloadWithProgress(url, itag, resolution) {
    const modal = document.getElementById('progress-modal');
    const indicator = document.getElementById('progress-indicator');
    const percentText = document.getElementById('progress-percent');
    const bytesText = document.getElementById('progress-bytes');
    const titleText = document.getElementById('progress-title');

    modal.style.display = 'flex';
    document.getElementById('turbo-badge').style.display = 'inline-block';

    // Initializing feedback sequence
    titleText.innerText = `Connecting to high-speed servers...`;
    indicator.style.width = '0%';
    percentText.innerText = '0%';
    bytesText.innerText = 'Allocating performance buffers...';

    const initInterval = setInterval(() => {
        if (titleText.innerText.includes("Connecting")) {
            titleText.innerText = "Securing media streams...";
            bytesText.innerText = "Bypassing server throttling...";
        } else if (titleText.innerText.includes("Securing")) {
            titleText.innerText = "Accelerating multi-thread engine...";
            bytesText.innerText = "Splitting video into 32 segments...";
        }
    }, 2000);

    downloadController = new AbortController();

    try {
        const startTime = Date.now();
        const response = await fetch(`/api/download?url=${url}&itag=${itag}`, {
            signal: downloadController.signal
        });

        clearInterval(initInterval);

        if (!response.ok) throw new Error("Download failed on server.");

        const contentLength = response.headers.get('content-length');
        if (!contentLength) throw new Error("Unable to track progress (no content-length).");

        const total = parseInt(contentLength, 10);
        let loaded = 0;

        const reader = response.body.getReader();
        const chunks = [];

        titleText.innerText = `Downloading ${resolution}...`;

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            chunks.push(value);
            loaded += value.length;

            // Update UI
            const percent = Math.round((loaded / total) * 100);
            const loadedMB = (loaded / (1024 * 1024)).toFixed(1);
            const totalMB = (total / (1024 * 1024)).toFixed(1);

            indicator.style.width = `${percent}%`;
            percentText.innerText = `${percent}%`;
            bytesText.innerText = `${loadedMB} MB / ${totalMB} MB`;
        }

        // Final UI update
        indicator.style.width = '100%';
        percentText.innerText = '100%';
        titleText.innerText = "Finalizing download...";

        // Combine chunks and trigger download
        const blob = new Blob(chunks);
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');

        // Try to get filename from header
        const disposition = response.headers.get('content-disposition');
        let filename = 'download.mp4';
        if (disposition && disposition.indexOf('filename=') !== -1) {
            filename = disposition.split('filename=')[1];
            filename = filename.replace(/['"]/g, '').trim();
        }

        a.href = downloadUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(downloadUrl);

        setTimeout(() => { modal.style.display = 'none'; }, 1000);

    } catch (err) {
        if (err.name === 'AbortError') {
            console.log("Download cancelled by user.");
        } else {
            alert("Error: " + err.message);
        }
        modal.style.display = 'none';
    }
}

function abortDownload() {
    if (downloadController) {
        downloadController.abort();
    }
}

// Global Event Listeners
document.addEventListener('DOMContentLoaded', () => {
    const urlInput = document.getElementById('video-url');
    if (urlInput) {
        urlInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') analyzeVideo();
        });
    }

    // Handle Navbar links
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        if (link.innerText === 'Thumbnails') {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                urlInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
                urlInput.focus();
                // Brief glow effect on input to guide user
                urlInput.style.boxShadow = '0 0 20px var(--primary)';
                setTimeout(() => { urlInput.style.boxShadow = ''; }, 1500);
            });
        }
    });
});
