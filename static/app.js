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

// ============================================================================
// HEATMAP ANALYSIS FUNCTIONALITY
// ============================================================================

let heatmapChart = null;
let currentHeatmapUrl = '';

function switchTab(tabName, event) {
    // Update tab buttons
    const tabButtons = document.querySelectorAll('.tab-button');
    tabButtons.forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');

    // Update tab content
    const downloadTab = document.getElementById('downloadTab');
    const heatmapTab = document.getElementById('heatmapTab');

    if (tabName === 'download') {
        downloadTab.style.display = 'block';
        heatmapTab.style.display = 'none';
    } else if (tabName === 'heatmap') {
        downloadTab.style.display = 'none';
        heatmapTab.style.display = 'block';
    }
}

async function analyzeHeatmap() {
    const url = document.getElementById('heatmapUrlInput').value.trim();
    const analyzeBtn = document.getElementById('analyzeBtn');
    const heatmapStatus = document.getElementById('heatmapStatus');
    const heatmapResults = document.getElementById('heatmapResults');

    if (!url) {
        showHeatmapStatus('Please enter a YouTube URL', 'error');
        return;
    }

    if (!url.includes('youtube.com') && !url.includes('youtu.be')) {
        showHeatmapStatus('Please enter a valid YouTube URL', 'error');
        return;
    }

    analyzeBtn.disabled = true;
    showHeatmapStatus('Analyzing video heatmap... This may take a moment.', 'loading');
    heatmapResults.style.display = 'none';

    try {
        const response = await fetch(`/youtube/heatmap?url=${encodeURIComponent(url)}`);
        const data = await response.json();

        if (response.ok) {
            currentHeatmapUrl = url; // Store for clip downloads
            displayHeatmapResults(data);
            showHeatmapStatus('', '');
            heatmapStatus.style.display = 'none';
            heatmapResults.style.display = 'block';
        } else {
            showHeatmapStatus(`✗ ${data.detail}`, 'error');
        }
    } catch (error) {
        showHeatmapStatus(`✗ Error: ${error.message}`, 'error');
    } finally {
        analyzeBtn.disabled = false;
    }
}

function displayHeatmapResults(data) {
    // Display video info
    document.getElementById('heatmapVideoTitle').textContent = data.video_info.title;
    document.getElementById('heatmapVideoMeta').textContent =
        `Duration: ${data.video_info.duration_hhmmss} • ${data.captions_available ? data.total_captions + ' captions available' : 'No captions available'}`;

    // Display baseline statistics
    const baseline = data.baseline;
    document.getElementById('baselineMean').textContent = baseline.mean.toFixed(6);
    document.getElementById('baselineMedian').textContent = baseline.median.toFixed(6);
    document.getElementById('baselineStdDev').textContent = baseline.std_dev.toFixed(6);
    document.getElementById('peakThreshold').textContent = (baseline.mean * 2).toFixed(6);

    // Create heatmap chart
    createHeatmapChart(data.markers, baseline);

    // Display peaks
    displayPeaks(data.peaks);
}

function createHeatmapChart(markers, baseline) {
    const ctx = document.getElementById('heatmapChart');

    // Destroy existing chart if it exists
    if (heatmapChart) {
        heatmapChart.destroy();
    }

    // Prepare data
    const labels = markers.map(m => m.start_hhmmss);
    const intensities = markers.map(m => m.intensity);
    const baselineLine = markers.map(() => baseline.mean);
    const thresholdLine = markers.map(() => baseline.mean * 2);

    // Create gradient
    const gradient = ctx.getContext('2d').createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, 'rgba(255, 99, 132, 0.8)');
    gradient.addColorStop(0.5, 'rgba(255, 206, 86, 0.8)');
    gradient.addColorStop(1, 'rgba(75, 192, 192, 0.8)');

    heatmapChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Replay Intensity',
                    data: intensities,
                    borderColor: 'rgba(102, 126, 234, 1)',
                    backgroundColor: gradient,
                    fill: true,
                    tension: 0.4,
                    pointRadius: 0,
                    borderWidth: 2
                },
                {
                    label: 'Baseline (Mean)',
                    data: baselineLine,
                    borderColor: 'rgba(128, 128, 128, 0.6)',
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0,
                    borderWidth: 1
                },
                {
                    label: 'Peak Threshold (2x)',
                    data: thresholdLine,
                    borderColor: 'rgba(255, 99, 132, 0.6)',
                    borderDash: [10, 5],
                    fill: false,
                    pointRadius: 0,
                    borderWidth: 2
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    enabled: true,
                    callbacks: {
                        title: function(context) {
                            return 'Time: ' + context[0].label;
                        },
                        label: function(context) {
                            if (context.datasetIndex === 0) {
                                return 'Intensity: ' + context.parsed.y.toFixed(6);
                            }
                            return context.dataset.label + ': ' + context.parsed.y.toFixed(6);
                        }
                    }
                }
            },
            scales: {
                x: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Timestamp'
                    },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45,
                        autoSkip: true,
                        maxTicksLimit: 20
                    }
                },
                y: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Replay Intensity'
                    },
                    beginAtZero: true
                }
            }
        }
    });
}

function displayPeaks(peaks) {
    const peaksList = document.getElementById('peaksList');
    const peakCount = document.getElementById('peakCount');

    peakCount.textContent = peaks.length;

    if (peaks.length === 0) {
        peaksList.innerHTML = '<p class="no-peaks">No significant peaks detected. Try a video with more engagement variance.</p>';
        return;
    }

    // Sort peaks by intensity (highest first)
    const sortedPeaks = [...peaks].sort((a, b) => b.max_intensity - a.max_intensity);

    let html = '';
    sortedPeaks.forEach((peak, index) => {
        const hasCaption = peak.captions && peak.captions.length > 0;

        html += `
            <div class="peak-card">
                <div class="peak-header">
                    <span class="peak-number">#${index + 1}</span>
                    <span class="peak-timecode">${peak.in_timecode} → ${peak.out_timecode}</span>
                    <span class="peak-duration">${peak.duration.toFixed(1)}s</span>
                </div>
                <div class="peak-stats">
                    <div class="peak-stat">
                        <span class="peak-stat-label">Intensity:</span>
                        <span class="peak-stat-value">${peak.max_intensity.toFixed(6)}</span>
                    </div>
                    <div class="peak-stat">
                        <span class="peak-stat-label">vs Baseline:</span>
                        <span class="peak-stat-value">${peak.intensity_vs_baseline.toFixed(2)}x</span>
                    </div>
                </div>
                ${hasCaption ? `
                    <div class="peak-captions">
                        <h5>📝 Captions:</h5>
                        <div class="caption-list">
                            ${peak.captions.map(cap => `
                                <div class="caption-item">
                                    <span class="caption-time">[${cap.timecode}]</span>
                                    <span class="caption-text">${cap.text}</span>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                ` : '<p class="no-captions">No captions available for this segment</p>'}
                <div class="peak-actions">
                    <button class="copy-timecode-btn" onclick="copyTimecode('${peak.in_timecode}', '${peak.out_timecode}', event)">
                        Copy Timecodes
                    </button>
                    <button class="download-clip-btn" onclick="downloadClip('${peak.in_seconds}', '${peak.out_seconds}', event)">
                        Download Clip
                    </button>
                </div>
            </div>
        `;
    });

    peaksList.innerHTML = html;
}

function copyTimecode(inTime, outTime, event) {
    const text = `IN: ${inTime}\nOUT: ${outTime}`;
    navigator.clipboard.writeText(text).then(() => {
        // Show temporary success message
        const btn = event.target;
        const originalText = btn.textContent;
        btn.textContent = '✓ Copied!';
        btn.style.backgroundColor = '#28a745';
        setTimeout(() => {
            btn.textContent = originalText;
            btn.style.backgroundColor = '';
        }, 2000);
    }).catch(err => {
        console.error('Failed to copy:', err);
    });
}

function showHeatmapStatus(message, type) {
    const heatmapStatus = document.getElementById('heatmapStatus');
    heatmapStatus.textContent = message;
    heatmapStatus.className = type;
    heatmapStatus.style.display = message ? 'block' : 'none';
}

async function downloadClip(startSeconds, endSeconds, event) {
    if (!currentHeatmapUrl) {
        alert('Error: No video URL available. Please re-analyze the video.');
        return;
    }

    const btn = event.target;
    const originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = 'Downloading...';

    try {
        const response = await fetch('/youtube/download-clip', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: new URLSearchParams({
                url: currentHeatmapUrl,
                start_time: startSeconds,
                end_time: endSeconds,
                padding: 5.0,
                format: 'best'
            })
        });

        const data = await response.json();

        if (response.ok) {
            btn.textContent = 'Downloaded!';
            btn.style.backgroundColor = '#28a745';

            // Show success message
            const duration = (endSeconds - startSeconds + 10).toFixed(1);
            showHeatmapStatus(`Clip downloaded successfully! (${duration}s with 5s padding on each side)`, 'success');

            setTimeout(() => {
                btn.textContent = originalText;
                btn.style.backgroundColor = '';
                btn.disabled = false;
            }, 3000);
        } else {
            btn.textContent = 'Failed';
            btn.style.backgroundColor = '#dc3545';
            showHeatmapStatus(`Error: ${data.detail}`, 'error');

            setTimeout(() => {
                btn.textContent = originalText;
                btn.style.backgroundColor = '';
                btn.disabled = false;
            }, 3000);
        }
    } catch (error) {
        btn.textContent = 'Error';
        btn.style.backgroundColor = '#dc3545';
        showHeatmapStatus(`Error: ${error.message}`, 'error');

        setTimeout(() => {
            btn.textContent = originalText;
            btn.style.backgroundColor = '';
            btn.disabled = false;
        }, 3000);
    }
}

// Allow Enter key for heatmap analysis
const heatmapUrlInput = document.getElementById('heatmapUrlInput');
if (heatmapUrlInput) {
    heatmapUrlInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            analyzeHeatmap();
        }
    });
}
