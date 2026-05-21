const form = document.querySelector("#tryOnForm");
const personInput = document.querySelector("#personImage");
const garmentInput = document.querySelector("#garmentImage");
const personPreview = document.querySelector("#personPreview");
const garmentPreview = document.querySelector("#garmentPreview");
const stepsInput = document.querySelector("#steps");
const stepsValue = document.querySelector("#stepsValue");
const submitButton = document.querySelector("#submitButton");
const resultStage = document.querySelector("#resultStage");
const resultImage = document.querySelector("#resultImage");
const resultEmpty = document.querySelector("#resultEmpty");
const errorBox = document.querySelector("#errorBox");
const downloadLink = document.querySelector("#downloadLink");
const serviceStatus = document.querySelector("#serviceStatus");

let resultUrl = null;
let previewUrls = new WeakMap();

function setPreview(input, image) {
  const file = input.files && input.files[0];
  const zone = input.closest(".dropzone");
  const previousUrl = previewUrls.get(image);

  if (previousUrl) {
    URL.revokeObjectURL(previousUrl);
    previewUrls.delete(image);
  }

  if (!file) {
    image.removeAttribute("src");
    zone.classList.remove("has-image");
    return;
  }

  const url = URL.createObjectURL(file);
  previewUrls.set(image, url);
  image.src = url;
  zone.classList.add("has-image");
}

async function checkHealth() {
  try {
    const response = await fetch("/health");
    if (!response.ok) {
      throw new Error("API is not ready");
    }

    serviceStatus.textContent = "FASHN ready";
    serviceStatus.className = "status ok";
  } catch {
    serviceStatus.textContent = "API offline";
    serviceStatus.className = "status bad";
  }
}

function showError(message) {
  errorBox.textContent = cleanError(message);
  errorBox.classList.remove("hidden");
}

function cleanError(message) {
  try {
    const payload = JSON.parse(message);
    return payload.detail || message;
  } catch {
    return message;
  }
}

function clearError() {
  errorBox.textContent = "";
  errorBox.classList.add("hidden");
}

function setLoading(isLoading) {
  submitButton.disabled = isLoading;
  submitButton.querySelector("span").textContent = isLoading ? "Generating..." : "Generate try-on";
  resultStage.classList.toggle("loading", isLoading);

  if (isLoading) {
    resultStage.classList.remove("has-result");
    resultEmpty.textContent = "Generating photorealistic try-on...";
    downloadLink.classList.add("hidden");
  }
}

function setResult(blob) {
  if (resultUrl) {
    URL.revokeObjectURL(resultUrl);
  }

  resultUrl = URL.createObjectURL(blob);
  resultImage.src = resultUrl;
  downloadLink.href = resultUrl;
  downloadLink.classList.remove("hidden");
  resultStage.classList.add("has-result");
}

async function submitTryOn(event) {
  event.preventDefault();
  clearError();
  setLoading(true);

  const body = new FormData(form);
  if (!document.querySelector("#segmentationFree").checked) {
    body.set("segmentation_free", "false");
  }

  try {
    const response = await fetch("/v1/try-on", {
      method: "POST",
      body,
    });

    if (!response.ok) {
      const text = await response.text();
      throw new Error(text || `Generation failed: ${response.status}`);
    }

    const blob = await response.blob();
    setResult(blob);
  } catch (error) {
    resultEmpty.textContent = "Result preview will appear here.";
    showError(error.message);
  } finally {
    setLoading(false);
  }
}

personInput.addEventListener("change", () => setPreview(personInput, personPreview));
garmentInput.addEventListener("change", () => setPreview(garmentInput, garmentPreview));
stepsInput.addEventListener("input", () => {
  stepsValue.textContent = stepsInput.value;
});
form.addEventListener("submit", submitTryOn);

checkHealth();
