// ================= MODAL CONTROL =================
function openModal() {
    document.getElementById("modal").style.display = "flex";
}

function closeModal() {
    document.getElementById("modal").style.display = "none";
}

// Close modal when clicking outside
window.onclick = function (e) {
    const modal = document.getElementById("modal");
    if (e.target === modal) {
        modal.style.display = "none";
    }
};

// ================= CHART =================
window.onload = function () {
    const ctx = document.getElementById("studyChart");

    if (!ctx) return;

    const subjects = JSON.parse(ctx.dataset.subjects || "[]");
    const hours = JSON.parse(ctx.dataset.hours || "[]");

    new Chart(ctx, {
        type: "bar",
        data: {
            labels: subjects,
            datasets: [{
                label: "Study Hours",
                data: hours,
                backgroundColor: "#38bdf8",
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    labels: { color: "white" }
                }
            },
            scales: {
                x: { ticks: { color: "white" } },
                y: { ticks: { color: "white" } }
            }
        }
    });
};
