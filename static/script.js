const form = document.getElementById("summary-form");
const urlInput = document.getElementById("video-url");
const summaryLengthSelect = document.getElementById("summary-length");
const modeSelect = document.getElementById("mode");
const beginnerToggle = document.getElementById("beginner-toggle");
const submitBtn = document.getElementById("submit-btn");
const spinner = document.getElementById("spinner");
const errorMessage = document.getElementById("error-message");
const askQuestionInput = document.getElementById("ask-question");
const askBtn = document.getElementById("ask-btn");
const askAnswer = document.getElementById("ask-answer");
const result = document.getElementById("result");
const thumbnail = document.getElementById("thumbnail");
const summaryTitle = document.getElementById("summary-title");
const videoTypeBadge = document.getElementById("video-type-badge");
const themeToggle = document.getElementById("theme-toggle");
const insightTakeaway = document.getElementById("insight-takeaway");
const insightTopic = document.getElementById("insight-topic");
const insightLevel = document.getElementById("insight-level");
const insightSaved = document.getElementById("insight-saved");
const tabs = Array.from(document.querySelectorAll(".tab"));
const panels = Array.from(document.querySelectorAll(".tab-panel"));
const summaryOverview = document.getElementById("summary-overview");
const summaryKeyPoints = document.getElementById("summary-key-points");
const summaryExplanation = document.getElementById("summary-explanation");
const summaryRealWorld = document.getElementById("summary-real-world");
const summaryConclusion = document.getElementById("summary-conclusion");
const summaryTimestamps = document.getElementById("summary-timestamps");
const sectionOverview = document.getElementById("section-overview");
const sectionKeyPoints = document.getElementById("section-key-points");
const sectionExplanation = document.getElementById("section-explanation");
const sectionContext = document.getElementById("section-context");
const sectionConclusion = document.getElementById("section-conclusion");
const sectionTimestamps = document.getElementById("section-timestamps");
const explanationHeading = document.getElementById("explanation-heading");
const keyPointsHeading = document.getElementById("key-points-heading");

const YOUTUBE_URL_PATTERN = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+/i;

function setLoadingState(isLoading) {
    submitBtn.disabled = isLoading;
    spinner.classList.toggle("hidden", !isLoading);
}

function setError(message) {
    if (!message) {
        errorMessage.textContent = "";
        errorMessage.classList.add("hidden");
        return;
    }

    errorMessage.textContent = message;
    errorMessage.classList.remove("hidden");
}

function clearResult() {
    result.classList.add("hidden");
    thumbnail.src = "";
    summaryTitle.textContent = "TubeBrief Summary";
    videoTypeBadge.textContent = "";
    videoTypeBadge.className = "type-badge hidden";
    summaryOverview.replaceChildren();
    summaryKeyPoints.replaceChildren();
    summaryExplanation.replaceChildren();
    summaryRealWorld.replaceChildren();
    summaryConclusion.replaceChildren();
    summaryTimestamps.replaceChildren();
    insightTakeaway.textContent = "-";
    insightTopic.textContent = "-";
    insightLevel.textContent = "-";
    insightSaved.textContent = "-";
    askAnswer.textContent = "";
    askAnswer.classList.add("hidden");
    sectionOverview.classList.add("hidden");
    sectionKeyPoints.classList.add("hidden");
    sectionExplanation.classList.add("hidden");
    sectionContext.classList.add("hidden");
    sectionConclusion.classList.add("hidden");
    sectionTimestamps.classList.add("hidden");
}

function setActiveTab(tabName) {
    tabs.forEach((tab) => {
        tab.classList.toggle("active", tab.dataset.tab === tabName);
    });
    panels.forEach((panel) => {
        panel.classList.toggle("active", panel.dataset.panel === tabName);
    });
}

function setModeLayout(mode) {
    sectionOverview.classList.add("hidden");
    sectionKeyPoints.classList.add("hidden");
    sectionExplanation.classList.add("hidden");
    sectionContext.classList.add("hidden");
    sectionConclusion.classList.add("hidden");
    sectionTimestamps.classList.add("hidden");

    if (mode === "quick") {
        sectionOverview.classList.remove("hidden");
        sectionKeyPoints.classList.remove("hidden");
        keyPointsHeading.textContent = "Key Points";
        return;
    }

    if (mode === "beginner") {
        sectionExplanation.classList.remove("hidden");
        sectionKeyPoints.classList.remove("hidden");
        explanationHeading.textContent = "Simple Explanation";
        keyPointsHeading.textContent = "Easy Key Points";
        return;
    }

    sectionOverview.classList.remove("hidden");
    sectionKeyPoints.classList.remove("hidden");
    sectionExplanation.classList.remove("hidden");
    sectionContext.classList.remove("hidden");
    sectionConclusion.classList.remove("hidden");
    sectionTimestamps.classList.remove("hidden");
    explanationHeading.textContent = "Detailed Explanation";
    keyPointsHeading.textContent = "Key Insights";
}

function createParagraphs(text) {
    return (text || "")
        .split(/\n{2,}/)
        .map((paragraph) => paragraph.trim())
        .filter(Boolean);
}

function renderParagraphSection(container, text) {
    container.replaceChildren();

    for (const paragraph of createParagraphs(text)) {
        const element = document.createElement("p");
        element.textContent = paragraph;
        container.appendChild(element);
    }
}

function renderSummary(summary, features, mode) {
    summaryTitle.textContent = summary.title || "TubeBrief Summary";
    setModeLayout(mode);
    setActiveTab("summary");

    // Set video type badge
    if (summary.video_type) {
        const typeLower = summary.video_type.toLowerCase();
        videoTypeBadge.textContent = summary.video_type;
        videoTypeBadge.className = `type-badge ${typeLower}`;
        videoTypeBadge.classList.remove("hidden");
    } else {
        videoTypeBadge.classList.add("hidden");
    }

    renderParagraphSection(summaryOverview, summary.overview || "");

    summaryKeyPoints.replaceChildren();
    const points = mode === "detailed" ? (summary.key_insights || []) : (summary.key_points || []);
    for (const point of points) {
        const item = document.createElement("li");
        item.textContent = point;
        summaryKeyPoints.appendChild(item);
    }

    const explanationText = mode === "beginner" ? summary.simple_explanation : summary.detailed_explanation;
    renderParagraphSection(summaryExplanation, explanationText || "");
    renderParagraphSection(summaryRealWorld, summary.context || "");
    renderParagraphSection(summaryConclusion, summary.conclusion || "");

    summaryTimestamps.replaceChildren();
    for (const item of (features?.timestamp_highlights || [])) {
        const entry = document.createElement("li");
        entry.textContent = `${item.timestamp} - ${item.highlight}`;
        summaryTimestamps.appendChild(entry);
    }

    const takeawaySource = (mode === "detailed" ? summary.key_insights : summary.key_points) || [];
    insightTakeaway.textContent = takeawaySource[0] || "-";
    insightTopic.textContent = summary.video_type ? summary.video_type.toUpperCase() : "GENERAL";
    insightLevel.textContent = mode === "beginner" ? "BEGINNER" : (mode === "quick" ? "FAST" : "DEEP");
    insightSaved.textContent = mode === "quick" ? "~12 min" : "~25 min";
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const youtubeUrl = urlInput.value.trim();
    const summaryLength = summaryLengthSelect.value;
    const mode = modeSelect.value;
    const explainLikeBeginner = beginnerToggle.checked;

    if (!YOUTUBE_URL_PATTERN.test(youtubeUrl)) {
        setError("Please enter a valid YouTube link.");
        return;
    }

    setError("");
    clearResult();
    setLoadingState(true);

    try {
        const response = await fetch("/summarize", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                video_url: youtubeUrl,
                summary_length: summaryLength,
                mode,
                explain_like_beginner: explainLikeBeginner,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Failed to summarize video.");
        }

        thumbnail.src = data.thumbnail_url;
        renderSummary(data.summary || {}, data.features || {}, data.mode || mode);
        result.classList.remove("hidden");
    } catch (error) {
        setError(error.message || "Something went wrong.");
    } finally {
        setLoadingState(false);
    }
});

tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
        setActiveTab(tab.dataset.tab);
    });
});

themeToggle.addEventListener("change", () => {
    document.body.classList.toggle("theme-light", !themeToggle.checked);
    document.body.classList.toggle("theme-dark", themeToggle.checked);
});

askBtn.addEventListener("click", async () => {
    const youtubeUrl = urlInput.value.trim();
    const question = askQuestionInput.value.trim();

    if (!YOUTUBE_URL_PATTERN.test(youtubeUrl)) {
        setError("Please enter a valid YouTube link first.");
        return;
    }
    if (!question) {
        setError("Please enter a question for the video.");
        return;
    }

    setError("");
    askBtn.disabled = true;
    askAnswer.classList.remove("hidden");
    askAnswer.textContent = "Thinking...";

    try {
        const response = await fetch("/ask-video", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                video_url: youtubeUrl,
                question,
            }),
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error || "Failed to answer question.");
        }

        askAnswer.textContent = data.answer || "No answer available.";
    } catch (error) {
        setError(error.message || "Something went wrong.");
        askAnswer.textContent = "";
        askAnswer.classList.add("hidden");
    } finally {
        askBtn.disabled = false;
    }
});
