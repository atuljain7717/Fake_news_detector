/* =====================================================
   TruthLens AI - Main JavaScript
===================================================== */

(function () {
    "use strict";

    /* =====================================================
       THEME TOGGLE
    ===================================================== */

    const root = document.documentElement;
    const themeToggleBtns = document.querySelectorAll(".theme-toggle-btn");

    function applyTheme(theme) {
        root.setAttribute("data-theme", theme);

        try {
            localStorage.setItem("fnd-theme", theme);
        } catch (error) {
            console.warn("Could not save theme:", error);
        }

        themeToggleBtns.forEach((btn) => {
            const icon = btn.querySelector("i");

            if (icon) {
                icon.className =
                    theme === "light"
                        ? "bi bi-moon-stars-fill"
                        : "bi bi-sun-fill";
            }
        });
    }

    let savedTheme = "dark";

    try {
        savedTheme = localStorage.getItem("fnd-theme") || "dark";
    } catch (error) {
        console.warn("Could not read theme:", error);
    }

    applyTheme(savedTheme);

    themeToggleBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
            const current =
                root.getAttribute("data-theme") || "dark";

            applyTheme(
                current === "dark"
                    ? "light"
                    : "dark"
            );
        });
    });


    /* =====================================================
       TOAST
    ===================================================== */

    window.showToast = function (message, type = "info") {
        const toast = document.createElement("div");

        toast.className = `toast-custom ${type}`;

        const icon =
            type === "success"
                ? "bi-check-circle-fill"
                : type === "error"
                    ? "bi-x-circle-fill"
                    : "bi-info-circle-fill";

        toast.innerHTML = `
            <i class="bi ${icon} me-2"></i>
            ${escapeHtml(String(message))}
        `;

        document.body.appendChild(toast);

        requestAnimationFrame(() => {
            toast.classList.add("show");
        });

        setTimeout(() => {
            toast.classList.remove("show");

            setTimeout(() => {
                toast.remove();
            }, 350);
        }, 3500);
    };


    /* =====================================================
       SMOOTH SCROLL
    ===================================================== */

    document
        .querySelectorAll('a[href^="#"]')
        .forEach((link) => {

            link.addEventListener("click", (event) => {

                const targetId =
                    link.getAttribute("href");

                if (!targetId || targetId === "#") {
                    return;
                }

                const target =
                    document.querySelector(targetId);

                if (target) {
                    event.preventDefault();

                    target.scrollIntoView({
                        behavior: "smooth",
                        block: "start"
                    });
                }
            });
        });


    /* =====================================================
       DETECTOR ELEMENTS
    ===================================================== */

    const newsInput =
        document.getElementById("newsInput");

    /*
       If this is not the detector page,
       stop detector-specific JavaScript.
    */

    if (!newsInput) {
        return;
    }

    const charCounter =
        document.getElementById("charCounter");

    const wordCounter =
        document.getElementById("wordCounter");

    const analyzeBtn =
        document.getElementById("analyzeBtn");

    const loaderOverlay =
        document.getElementById("loaderOverlay");

    const resultSection =
        document.getElementById("resultSection");

    const exampleFakeBtn =
        document.getElementById("exampleFakeBtn");

    const exampleRealBtn =
        document.getElementById("exampleRealBtn");

    const clearBtn =
        document.getElementById("clearBtn");

    const voiceBtn =
        document.getElementById("voiceBtn");

    const historyList =
        document.getElementById("historyList");

    const clearHistoryBtn =
        document.getElementById("clearHistoryBtn");


    const MIN_CHARS = 30;
    const MAX_CHARS = 20000;

    let lastResult = null;

    let csrfToken =
        document.querySelector(
            'meta[name="csrf-token"]'
        )?.content || "";


    /* =====================================================
       COUNTERS
    ===================================================== */

    function updateCounters() {

        const length =
            newsInput.value.length;

        const words =
            newsInput.value.trim()
                ? newsInput.value
                    .trim()
                    .split(/\s+/)
                    .length
                : 0;

        if (charCounter) {
            charCounter.textContent =
                `${length} / ${MAX_CHARS} characters`;
        }

        if (wordCounter) {
            wordCounter.textContent =
                `${words} words`;
        }

        if (charCounter) {

            if (
                length > 0 &&
                length < MIN_CHARS
            ) {
                charCounter.classList.add(
                    "text-danger"
                );
            } else if (
                length > MAX_CHARS
            ) {
                charCounter.classList.add(
                    "text-danger"
                );
            } else {
                charCounter.classList.remove(
                    "text-danger"
                );
            }
        }

        if (analyzeBtn) {

            if (
                length >= MIN_CHARS &&
                length <= MAX_CHARS
            ) {
                analyzeBtn.removeAttribute(
                    "disabled"
                );
            } else {
                analyzeBtn.setAttribute(
                    "disabled",
                    "disabled"
                );
            }
        }
    }

    newsInput.addEventListener(
        "input",
        updateCounters
    );

    updateCounters();


    /* =====================================================
       SAMPLE ARTICLES
    ===================================================== */

    async function loadSample(kind) {

        try {

            const response =
                await fetch(
                    `/api/sample/${kind}`
                );

            const data =
                await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.error ||
                    "Unable to load sample."
                );
            }

            newsInput.value =
                data.text || "";

            updateCounters();

            newsInput.scrollIntoView({
                behavior: "smooth",
                block: "center"
            });

            window.showToast(
                `Loaded example ${kind} news article.`,
                "info"
            );

        } catch (error) {

            console.error(
                "Sample error:",
                error
            );

            window.showToast(
                "Could not load example article.",
                "error"
            );
        }
    }

    exampleFakeBtn?.addEventListener(
        "click",
        () => loadSample("fake")
    );

    exampleRealBtn?.addEventListener(
        "click",
        () => loadSample("real")
    );


    /* =====================================================
       CLEAR BUTTON
    ===================================================== */

    clearBtn?.addEventListener(
        "click",
        () => {

            newsInput.value = "";

            updateCounters();

            if (resultSection) {
                resultSection.innerHTML = "";
            }

            newsInput.focus();
        }
    );


    /* =====================================================
       VOICE INPUT
    ===================================================== */

    if (voiceBtn) {

        const SpeechRecognition =
            window.SpeechRecognition ||
            window.webkitSpeechRecognition;

        if (!SpeechRecognition) {

            voiceBtn.style.display = "none";

        } else {

            let recognizing = false;

            const recognition =
                new SpeechRecognition();

            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = "en-US";

            recognition.onresult =
                (event) => {

                    let transcript = "";

                    for (
                        let i = event.resultIndex;
                        i < event.results.length;
                        i++
                    ) {
                        transcript +=
                            event.results[i][0]
                                .transcript;
                    }

                    newsInput.value =
                        (
                            newsInput.value +
                            " " +
                            transcript
                        ).trim();

                    updateCounters();
                };

            recognition.onerror =
                (event) => {

                    console.error(
                        "Speech recognition error:",
                        event
                    );

                    window.showToast(
                        "Voice input error. Please try again.",
                        "error"
                    );
                };

            recognition.onend =
                () => {

                    recognizing = false;

                    voiceBtn.classList.remove(
                        "btn-gradient"
                    );
                };

            voiceBtn.addEventListener(
                "click",
                () => {

                    if (recognizing) {

                        recognition.stop();

                        recognizing = false;

                        voiceBtn.classList.remove(
                            "btn-gradient"
                        );

                    } else {

                        try {

                            recognition.start();

                            recognizing = true;

                            voiceBtn.classList.add(
                                "btn-gradient"
                            );

                            window.showToast(
                                "Listening... speak now.",
                                "info"
                            );

                        } catch (error) {

                            console.error(
                                "Speech start error:",
                                error
                            );
                        }
                    }
                }
            );
        }
    }


    /* =====================================================
       TEXT TO SPEECH
    ===================================================== */

    function speakText(text) {

        if (
            !("speechSynthesis" in window)
        ) {

            window.showToast(
                "Text-to-speech is not supported.",
                "error"
            );

            return;
        }

        window.speechSynthesis.cancel();

        const utterance =
            new SpeechSynthesisUtterance(text);

        utterance.rate = 1;

        window.speechSynthesis.speak(
            utterance
        );
    }


    /* =====================================================
       HTML ESCAPE
    ===================================================== */

    function escapeHtml(value) {

        const div =
            document.createElement("div");

        div.textContent =
            value == null
                ? ""
                : String(value);

        return div.innerHTML;
    }


    /* =====================================================
       HIGHLIGHT TEXT
    ===================================================== */

    function highlightText(
        text,
        suspiciousWords
    ) {

        let html =
            escapeHtml(text);

        if (
            !Array.isArray(
                suspiciousWords
            ) ||
            suspiciousWords.length === 0
        ) {
            return html;
        }

        suspiciousWords.forEach(
            (word) => {

                if (
                    !word ||
                    String(word).length < 3
                ) {
                    return;
                }

                const safeWord =
                    String(word).replace(
                        /[.*+?^${}()|[\]\\]/g,
                        "\\$&"
                    );

                const regex =
                    new RegExp(
                        `\\b(${safeWord}\\w*)`,
                        "gi"
                    );

                html =
                    html.replace(
                        regex,
                        '<mark class="suspicious-word">$1</mark>'
                    );
            }
        );

        return html;
    }


    /* =====================================================
       HISTORY
    ===================================================== */

    function loadHistory() {

        try {

            return JSON.parse(
                sessionStorage.getItem(
                    "fnd-history"
                ) || "[]"
            );

        } catch (error) {

            console.warn(
                "History loading failed:",
                error
            );

            return [];
        }
    }


    function saveHistory(entries) {

        try {

            sessionStorage.setItem(
                "fnd-history",
                JSON.stringify(
                    entries.slice(0, 10)
                )
            );

        } catch (error) {

            console.warn(
                "History saving failed:",
                error
            );
        }
    }


    function renderHistory() {

        if (!historyList) {
            return;
        }

        const entries =
            loadHistory();

        if (entries.length === 0) {

            historyList.innerHTML =
                `
                <p class="text-secondary-custom small mb-0">
                    No predictions yet this session.
                </p>
                `;

            return;
        }

        historyList.innerHTML =
            entries
                .map((entry) => {

                    const labelClass =
                        entry.label === "FAKE"
                            ? "text-danger"
                            : "text-success";

                    return `
                    <div class="history-item d-flex justify-content-between align-items-center">

                        <span>
                            <strong class="${labelClass}">
                                ${escapeHtml(entry.label)}
                            </strong>

                            &middot;

                            ${escapeHtml(entry.confidence)}%

                            &middot;

                            <span class="text-secondary-custom">
                                ${escapeHtml(entry.snippet)}
                            </span>
                        </span>

                        <span class="text-secondary-custom small">
                            ${escapeHtml(entry.time)}
                        </span>

                    </div>
                    `;
                })
                .join("");
    }


    function addToHistory(
        text,
        result
    ) {

        const entries =
            loadHistory();

        entries.unshift({

            label:
                result.label,

            confidence:
                result.confidence,

            snippet:
                text.slice(0, 40) +
                (
                    text.length > 40
                        ? "..."
                        : ""
                ),

            time:
                new Date()
                    .toLocaleTimeString()
        });

        saveHistory(entries);

        renderHistory();
    }


    clearHistoryBtn?.addEventListener(
        "click",
        () => {

            try {
                sessionStorage.removeItem(
                    "fnd-history"
                );
            } catch (error) {
                console.warn(error);
            }

            renderHistory();

            window.showToast(
                "History cleared.",
                "info"
            );
        }
    );

    renderHistory();


    /* =====================================================
       ANALYZE ARTICLE
    ===================================================== */

    async function analyzeArticle() {

        const text =
            newsInput.value.trim();

        if (text.length < MIN_CHARS) {

            window.showToast(
                `Please enter at least ${MIN_CHARS} characters.`,
                "error"
            );

            return;
        }

        if (text.length > MAX_CHARS) {

            window.showToast(
                `Article cannot exceed ${MAX_CHARS} characters.`,
                "error"
            );

            return;
        }

        if (loaderOverlay) {
            loaderOverlay.classList.add(
                "active"
            );
        }

        if (resultSection) {
            resultSection.innerHTML = "";
        }

        if (analyzeBtn) {
            analyzeBtn.setAttribute(
                "disabled",
                "disabled"
            );
        }

        try {

            const response =
                await fetch(
                    "/api/predict",
                    {
                        method: "POST",

                        headers: {
                            "Content-Type":
                                "application/json",

                            "X-CSRF-Token":
                                csrfToken
                        },

                        body: JSON.stringify({
                            text: text,
                            csrf_token:
                                csrfToken
                        })
                    }
                );

            const data =
                await response.json();

            if (
                !response.ok ||
                !data.success
            ) {

                throw new Error(
                    data.error ||
                    "Prediction failed."
                );
            }

            lastResult = {
                ...data.data,
                original_text: text
            };

            renderResult(
                lastResult
            );

            addToHistory(
                text,
                lastResult
            );

            window.showToast(
                "Analysis complete!",
                "success"
            );

        } catch (error) {

            console.error(
                "Prediction error:",
                error
            );

            window.showToast(
                error.message ||
                "Network error. Please try again.",
                "error"
            );

        } finally {

            if (loaderOverlay) {
                loaderOverlay.classList.remove(
                    "active"
                );
            }

            updateCounters();
        }
    }


    analyzeBtn?.addEventListener(
        "click",
        analyzeArticle
    );


    /* =====================================================
       RESULT SUMMARY
    ===================================================== */

    function resultSummaryText(
        result
    ) {

        return (
            `TruthLens AI - Fake News Detector\n\n` +
            `Label: ${result.label}\n` +
            `Confidence: ${result.confidence}%\n` +
            `Prediction Time: ${result.prediction_time_ms ?? "N/A"} ms\n` +
            `Model: ${result.model_name ?? "N/A"}\n` +
            `Word Count: ${result.word_count ?? "N/A"}\n` +
            `Keywords: ${(result.keywords || []).join(", ") || "None"}\n` +
            `Suspicious Words: ${(result.suspicious_words || []).join(", ") || "None"}`
        );
    }


    /* =====================================================
       COPY RESULT
    ===================================================== */

    function copyResult(result) {

        const text =
            resultSummaryText(result);

        if (
            navigator.clipboard &&
            navigator.clipboard.writeText
        ) {

            navigator.clipboard
                .writeText(text)
                .then(() => {

                    window.showToast(
                        "Result copied to clipboard!",
                        "success"
                    );

                })
                .catch(() => {

                    window.showToast(
                        "Could not copy result.",
                        "error"
                    );
                });

        } else {

            window.showToast(
                "Clipboard is not supported.",
                "error"
            );
        }
    }


    /* =====================================================
       DOWNLOAD REPORT
    ===================================================== */

    function downloadReport(result) {

        const content =
            resultSummaryText(result) +
            `\n\nOriginal Article:\n${result.original_text}`;

        const blob =
            new Blob(
                [content],
                {
                    type: "text/plain;charset=utf-8"
                }
            );

        const url =
            URL.createObjectURL(blob);

        const anchor =
            document.createElement("a");

        anchor.href = url;

        anchor.download =
            `truthlens-report-${Date.now()}.txt`;

        document.body.appendChild(
            anchor
        );

        anchor.click();

        anchor.remove();

        URL.revokeObjectURL(url);

        window.showToast(
            "Report downloaded!",
            "success"
        );
    }


    /* =====================================================
       SHARE RESULT
    ===================================================== */

    async function shareResult(result) {

        const text =
            resultSummaryText(result);

        if (navigator.share) {

            try {

                await navigator.share({
                    title:
                        "TruthLens AI Result",
                    text: text
                });

            } catch (error) {

                if (
                    error.name !==
                    "AbortError"
                ) {
                    console.warn(
                        "Share failed:",
                        error
                    );
                }
            }

        } else {

            copyResult(result);

            window.showToast(
                "Sharing is not supported. Result copied instead.",
                "info"
            );
        }
    }


    /* =====================================================
       RENDER RESULT
    ===================================================== */

    function renderResult(result) {

        if (!resultSection) {
            return;
        }

        const isFake =
            String(result.label).toUpperCase()
            === "FAKE";

        const badgeClass =
            isFake
                ? "fake"
                : "real";

        const icon =
            isFake
                ? "bi-exclamation-triangle-fill"
                : "bi-patch-check-fill";

        const keywords =
            Array.isArray(result.keywords)
                ? result.keywords
                : [];

        const suspiciousWords =
            Array.isArray(
                result.suspicious_words
            )
                ? result.suspicious_words
                : [];

        const keywordsHtml =
            keywords
                .map(
                    (keyword) =>
                        `
                        <span class="keyword-chip">
                            ${escapeHtml(keyword)}
                        </span>
                        `
                )
                .join("");

        const suspiciousHtml =
            suspiciousWords
                .map(
                    (word) =>
                        `
                        <span class="keyword-chip suspicious">
                            ${escapeHtml(word)}
                        </span>
                        `
                )
                .join("");

        const confidence =
            Math.max(
                0,
                Math.min(
                    100,
                    Number(
                        result.confidence || 0
                    )
                )
            );

        const lowConfidenceWarning =
            result.low_confidence
                ? `
                    <div class="low-confidence-alert mt-3">
                        <i class="bi bi-exclamation-circle-fill me-2"></i>
                        Low confidence prediction. Please verify this article using trusted sources.
                    </div>
                `
                : "";

        resultSection.innerHTML = `
            <div
                class="glass p-4 mt-4 fade-in"
                id="resultCard"
            >

                <div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-3">

                    <span class="result-badge ${badgeClass}">
                        <i class="bi ${icon}"></i>
                        ${escapeHtml(result.label)} NEWS
                    </span>

                    <span class="text-secondary-custom small">
                        <i class="bi bi-clock-history me-1"></i>
                        Predicted in
                        ${escapeHtml(
                            result.prediction_time_ms ?? "N/A"
                        )}
                        ms
                    </span>

                </div>


                <p class="mb-1 fw-semibold">
                    Confidence Score:
                    ${confidence}%
                </p>


                <div class="confidence-bar-track mb-1">

                    <div
                        class="confidence-bar-fill ${badgeClass}"
                        style="width:0%"
                        id="confidenceBarFill"
                    ></div>

                </div>


                ${lowConfidenceWarning}


                <hr
                    class="my-4"
                    style="border-color:var(--glass-border)"
                >


                <h6 class="mb-2">
                    <i class="bi bi-lightbulb-fill me-2"></i>
                    Why this prediction?
                </h6>


                <p class="text-secondary-custom small mb-3">

                    The model analyzed word patterns,
                    tone and phrasing associated with
                    ${isFake
                        ? "misleading or sensationalized"
                        : "factual and editorially reviewed"}
                    news content.

                    Model used:
                    <strong>
                        ${escapeHtml(
                            result.model_name ?? "Machine Learning Model"
                        )}
                    </strong>.

                    Word count:
                    ${escapeHtml(
                        result.word_count ?? "N/A"
                    )}.

                </p>


                <h6 class="mb-2">
                    <i class="bi bi-key-fill me-2"></i>
                    Important Keywords
                </h6>


                <div class="mb-3">

                    ${
                        keywordsHtml ||
                        `
                        <span class="text-secondary-custom small">
                            No strong keywords detected.
                        </span>
                        `
                    }

                </div>


                ${
                    suspiciousHtml
                        ? `
                            <h6 class="mb-2">
                                <i class="bi bi-flag-fill me-2"></i>
                                Suspicious / Influential Words
                            </h6>

                            <div class="mb-3">
                                ${suspiciousHtml}
                            </div>
                        `
                        : ""
                }


                <h6 class="mb-2">
                    <i class="bi bi-card-text me-2"></i>
                    Highlighted Article
                </h6>


                <div
                    class="highlighted-text small p-3 rounded"
                    style="
                        background:rgba(255,255,255,0.05);
                        max-height:220px;
                        overflow-y:auto;
                    "
                >
                    ${highlightText(
                        result.original_text,
                        suspiciousWords
                    )}
                </div>


                <div class="d-flex flex-wrap gap-2 mt-4">

                    <button
                        class="tool-icon-btn"
                        id="copyResultBtn"
                        type="button"
                    >
                        <i class="bi bi-clipboard me-1"></i>
                        Copy
                    </button>


                    <button
                        class="tool-icon-btn"
                        id="downloadReportBtn"
                        type="button"
                    >
                        <i class="bi bi-download me-1"></i>
                        Download Report
                    </button>


                    <button
                        class="tool-icon-btn"
                        id="shareResultBtn"
                        type="button"
                    >
                        <i class="bi bi-share me-1"></i>
                        Share
                    </button>


                    <button
                        class="tool-icon-btn"
                        id="speakResultBtn"
                        type="button"
                    >
                        <i class="bi bi-volume-up me-1"></i>
                        Listen
                    </button>

                </div>

            </div>
        `;


        requestAnimationFrame(() => {

            const fill =
                document.getElementById(
                    "confidenceBarFill"
                );

            if (fill) {
                fill.style.width =
                    `${confidence}%`;
            }
        });


        document
            .getElementById(
                "copyResultBtn"
            )
            ?.addEventListener(
                "click",
                () => copyResult(result)
            );


        document
            .getElementById(
                "downloadReportBtn"
            )
            ?.addEventListener(
                "click",
                () => downloadReport(result)
            );


        document
            .getElementById(
                "shareResultBtn"
            )
            ?.addEventListener(
                "click",
                () => shareResult(result)
            );


        document
            .getElementById(
                "speakResultBtn"
            )
            ?.addEventListener(
                "click",
                () => {

                    speakText(
                        `This article was classified as ${result.label} news with ${confidence} percent confidence.`
                    );
                }
            );


        resultSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }

})();