const urlInput = document.getElementById('urlInput');
const getInfoBtn = document.getElementById('getInfoBtn');
const downloadBtn = document.getElementById('downloadBtn');
const status = document.getElementById('status');
const videoInfo = document.getElementById('videoInfo');
const formatsList = document.getElementById('formatsList');
const videoTitle = document.getElementById('videoTitle');
const videoMeta = document.getElementById('videoMeta');
const thumbnail = document.getElementById('thumbnail');

let currentUrl = '';
let videoData = null;

async function getVideoInfo() {
    const url = urlInput.value.trim();

    if (!url) {
        showStatus('Please enter a URL', 'error');
        return;
    }

    currentUrl = url;
    getInfoBtn.disabled = true;
    showStatus('Fetching video info...', 'loading');
    videoInfo.style.display = 'none';

    try {
        const response = await fetch(`/video-info?url=${encodeURIComponent(url)}`);
        const data = await response.json();

        if (response.ok) {
            videoData = data;
            displayVideoInfo(data);
            showStatus('', '');
            status.style.display = 'none';
        } else {
            showStatus(`✗ ${data.detail}`, 'error');
        }
    } catch (error) {
        showStatus(`✗ Error: ${error.message}`, 'error');
    } finally {
        getInfoBtn.disabled = false;
    }
}

function displayVideoInfo(data) {
    // Set video metadata
    videoTitle.textContent = data.title;

    let metaText = `${data.platform}`;
    if (data.uploader) {
        metaText += ` • ${data.uploader}`;
    }
    if (data.duration) {
        const minutes = Math.floor(data.duration / 60);
        const seconds = data.duration % 60;
        metaText += ` • ${minutes}:${seconds.toString().padStart(2, '0')}`;
    }
    videoMeta.textContent = metaText;

    // Set thumbnail
    if (data.thumbnail) {
        thumbnail.src = data.thumbnail;
        thumbnail.style.display = 'block';
    } else {
        thumbnail.style.display = 'none';
    }

    // Display formats
    formatsList.innerHTML = '';
    data.formats.forEach((format, index) => {
        const formatDiv = document.createElement('div');
        formatDiv.className = 'format-option';

        const radio = document.createElement('input');
        radio.type = 'radio';
        radio.name = 'format';
        radio.value = format.format_id;
        radio.id = `format-${index}`;

        // Auto-select the first (highest quality) format
        if (index === 0) {
            radio.checked = true;
            formatDiv.classList.add('selected');
        }

        const label = document.createElement('label');
        label.htmlFor = `format-${index}`;
        label.className = 'format-details';
        label.style.cursor = 'pointer';

        const qualityDiv = document.createElement('div');
        const qualitySpan = document.createElement('span');
        qualitySpan.className = 'format-quality';

        // Show resolution and FPS
        let qualityText = format.resolution;
        if (format.fps) {
            qualityText += ` @ ${format.fps}fps`;
        }
        qualitySpan.textContent = qualityText;
        qualityDiv.appendChild(qualitySpan);

        // Add "Best Quality" badge to the first option
        if (index === 0) {
            const badge = document.createElement('span');
            badge.className = 'format-badge';
            badge.textContent = 'BEST QUALITY';
            qualityDiv.appendChild(badge);
        }

        const sizeSpan = document.createElement('span');
        sizeSpan.className = 'format-size';
        if (format.filesize_mb) {
            sizeSpan.textContent = `${format.filesize_mb.toFixed(2)} MB`;
        } else if (format.tbr) {
            sizeSpan.textContent = `~${format.tbr.toFixed(0)} kbps`;
        } else {
            sizeSpan.textContent = 'Best available';
        }

        label.appendChild(qualityDiv);
        label.appendChild(sizeSpan);

        formatDiv.appendChild(radio);
        formatDiv.appendChild(label);

        // Make entire div clickable
        formatDiv.addEventListener('click', () => {
            document.querySelectorAll('.format-option').forEach(opt => {
                opt.classList.remove('selected');
            });
            formatDiv.classList.add('selected');
            radio.checked = true;
        });

        formatsList.appendChild(formatDiv);
    });

    videoInfo.style.display = 'block';
}

async function downloadSelectedFormat() {
    const selectedFormat = document.querySelector('input[name="format"]:checked');

    if (!selectedFormat) {
        showStatus('Please select a format', 'error');
        return;
    }

    downloadBtn.disabled = true;
    showStatus('Downloading...', 'loading');

    try {
        const response = await fetch('/download', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                url: currentUrl,
                format_id: selectedFormat.value
            })
        });

        const data = await response.json();

        if (response.ok) {
            showStatus(`✓ ${data.message}`, 'success');
            // Reset after successful download
            setTimeout(() => {
                urlInput.value = '';
                videoInfo.style.display = 'none';
                status.style.display = 'none';
            }, 3000);
        } else {
            showStatus(`✗ ${data.detail}`, 'error');
        }
    } catch (error) {
        showStatus(`✗ Error: ${error.message}`, 'error');
    } finally {
        downloadBtn.disabled = false;
    }
}

function showStatus(message, type) {
    status.textContent = message;
    status.className = type;
    status.style.display = message ? 'block' : 'none';
}

// Allow Enter key to get info
urlInput.addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        getVideoInfo();
    }
});
