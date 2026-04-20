let currentStep = 0;
const steps = document.querySelectorAll(".step");
const indicators = document.querySelectorAll(".step-indicator span");

function showStep(index) {
    steps.forEach((step, i) => {
        step.classList.remove("active");
        indicators[i].classList.remove("active");

        if (i === index) {
            step.classList.add("active");
            indicators[i].classList.add("active");
        }
    });
}

function nextStep() {
    if (currentStep < steps.length - 1) {
        currentStep++;
        showStep(currentStep);
    }
}

function prevStep() {
    if (currentStep > 0) {
        currentStep--;
        showStep(currentStep);
    }
}
