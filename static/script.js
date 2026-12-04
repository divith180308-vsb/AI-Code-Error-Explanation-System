
const codeInput = document.getElementById("code");
const languageInput = document.getElementById("language");
const resultBox = document.getElementById("result");
const loading = document.getElementById("loading");
const analyzeBtn = document.getElementById("analyzeBtn");
const errorMessage = document.getElementById("errorMessage");
const historyList = document.getElementById("historyList");


async function analyzeCode() {

    const code = codeInput.value.trim();
    const language = languageInput.value;

    errorMessage.hidden = true;

    if (!code) {
        showError("Please enter your programming code.");
        return;
    }

    loading.hidden = false;
    analyzeBtn.disabled = true;

    resultBox.textContent = "Gemini AI is analyzing your code...";

    try {

        const response = await fetch("/analyze", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                code: code,
                language: language
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Analysis failed.");
        }

        resultBox.textContent = data.result;

        await loadHistory();

    } catch (error) {

        resultBox.textContent = "Analysis failed.";
        showError(error.message);

    } finally {

        loading.hidden = true;
        analyzeBtn.disabled = false;

    }
}


function showError(message) {

    errorMessage.textContent = message;
    errorMessage.hidden = false;

}


function clearAll() {

    codeInput.value = "";

    languageInput.value = "Python";

    resultBox.textContent =
        "Your AI error explanation will appear here...";

    errorMessage.hidden = true;

}


async function copyResult() {

    const text = resultBox.textContent;

    try {

        await navigator.clipboard.writeText(text);

        alert("Result copied successfully!");

    } catch (error) {

        showError("Unable to copy. Please select and copy manually.");

    }
}


function downloadResult() {

    const text = resultBox.textContent;

    if (!text.trim()) {
        showError("There is no result to download.");
        return;
    }

    const blob = new Blob([text], {
        type: "text/plain;charset=utf-8"
    });

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "AI_Code_Analysis.txt";

    document.body.appendChild(link);

    link.click();
    link.remove();

    URL.revokeObjectURL(url);

}


async function loadHistory() {

    try {

        const response = await fetch("/history");

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error("Unable to load history.");
        }

        historyList.replaceChildren();

        if (data.history.length === 0) {

            const empty = document.createElement("p");
            empty.className = "empty-history";
            empty.textContent = "No analysis history available.";

            historyList.appendChild(empty);

            return;
        }

        data.history.forEach(item => {

            const card = document.createElement("div");
            card.className = "history-item";

            const heading = document.createElement("strong");
            heading.textContent =
                "#" + item.id + " - " + item.language;

            const date = document.createElement("p");
            date.textContent = "Created: " + item.created_at;

            const actions = document.createElement("div");
            actions.className = "history-actions";

            const viewButton = document.createElement("button");
            viewButton.className = "secondary-btn";
            viewButton.textContent = "View Result";

            viewButton.addEventListener("click", () => {
                resultBox.textContent = item.result;
                codeInput.value = item.code;
                languageInput.value = item.language;
                window.scrollTo({
                    top: 0,
                    behavior: "smooth"
                });
            });

            const deleteButton = document.createElement("button");
            deleteButton.className = "delete-btn";
            deleteButton.textContent = "Delete";

            deleteButton.addEventListener("click", () => {
                deleteHistory(item.id);
            });

            actions.appendChild(viewButton);
            actions.appendChild(deleteButton);

            card.appendChild(heading);
            card.appendChild(date);
            card.appendChild(actions);

            historyList.appendChild(card);

        });

    } catch (error) {

        historyList.textContent = "Unable to load analysis history.";

    }

}


async function deleteHistory(id) {

    if (!confirm("Delete this analysis record?")) {
        return;
    }

    try {

        const response = await fetch("/history/" + id, {
            method: "DELETE"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Delete failed.");
        }

        await loadHistory();

    } catch (error) {

        showError(error.message);

    }

}


async function clearHistory() {

    if (!confirm("Are you sure you want to delete all history?")) {
        return;
    }

    try {

        const response = await fetch("/history/clear", {
            method: "DELETE"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Unable to clear history.");
        }

        await loadHistory();

    } catch (error) {

        showError(error.message);

    }

}


document.addEventListener("DOMContentLoaded", loadHistory);
