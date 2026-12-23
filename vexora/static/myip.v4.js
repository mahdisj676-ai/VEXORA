(() => {
  "use strict";

  const root = document.documentElement;
  const ipNode = document.getElementById("ip");
  const statusNode = document.getElementById("status");
  const versionNode = document.getElementById("version");
  const copyButton = document.getElementById("copy");
  const refreshButton = document.getElementById("refresh");
  const refreshIcon = document.getElementById("refresh-icon");
  const sendBox = document.getElementById("send-box");
  const sendConsent = document.getElementById("send-consent");
  const sendButton = document.getElementById("send-report");
  const sendStatus = document.getElementById("send-status");

  let currentIp = root.dataset.ip || "";
  let reportSent = false;
  sendBox.hidden = root.dataset.reportEnabled !== "true";

  function showIp(ip, version, status) {
    currentIp = ip || "";
    ipNode.textContent = currentIp || "قابل دریافت نیست";
    statusNode.textContent = status || (currentIp
      ? "آی‌پی عمومی اتصال شما با موفقیت شناسایی شد."
      : "امکان تشخیص آی‌پی وجود ندارد.");
    versionNode.textContent = version || "";
    versionNode.hidden = !version;
    copyButton.disabled = !currentIp;
    sendButton.disabled = !currentIp || !sendConsent.checked || reportSent;
  }

  showIp(currentIp, root.dataset.ipVersion, root.dataset.initialStatus);

  async function loadIp() {
    refreshButton.disabled = true;
    refreshIcon.classList.add("spin");
    copyButton.disabled = true;
    sendButton.disabled = true;
    sendStatus.textContent = "";
    reportSent = false;
    statusNode.textContent = "در حال بررسی اتصال…";
    ipNode.textContent = "…";

    try {
      const response = await fetch("/api/ip", {
        method: "GET",
        cache: "no-store",
        credentials: "same-origin",
        headers: { "Accept": "application/json" }
      });
      const data = await response.json();
      if (!response.ok || !data.ok) {
        throw new Error(data.message || "دریافت آی‌پی ناموفق بود.");
      }
      showIp(data.ip, data.version, "آی‌پی با موفقیت به‌روزرسانی شد.");
    } catch (error) {
      showIp("", "", error.message || "ارتباط با سرور برقرار نشد.");
    } finally {
      refreshButton.disabled = false;
      refreshIcon.classList.remove("spin");
    }
  }

  function legacyCopy(value) {
    const field = document.createElement("textarea");
    field.value = value;
    field.setAttribute("readonly", "");
    field.setAttribute("aria-hidden", "true");
    field.style.position = "fixed";
    field.style.left = "0";
    field.style.top = "0";
    field.style.width = "2px";
    field.style.height = "2px";
    field.style.padding = "0";
    field.style.border = "0";
    field.style.opacity = "0.01";
    field.style.fontSize = "16px";
    document.body.appendChild(field);
    field.focus();
    field.select();
    field.setSelectionRange(0, field.value.length);
    let copied = false;
    try {
      copied = document.execCommand("copy");
    } finally {
      field.remove();
    }
    return copied;
  }

  async function copyIp() {
    if (!currentIp) return;
    try {
      if (navigator.clipboard && window.isSecureContext) {
        try {
          await navigator.clipboard.writeText(currentIp);
        } catch (nativeError) {
          if (!legacyCopy(currentIp)) throw nativeError;
        }
      } else if (!legacyCopy(currentIp)) {
        throw new Error("کپی خودکار در این مرورگر پشتیبانی نمی‌شود؛ آی‌پی را دستی انتخاب کن.");
      }
      statusNode.textContent = "آی‌پی با موفقیت کپی شد.";
    } catch (error) {
      statusNode.textContent = error.message || "کپی انجام نشد؛ آی‌پی را دستی انتخاب کن.";
    }
  }

  async function sendIpToOwner() {
    if (!currentIp || !sendConsent.checked || reportSent) return;
    sendButton.disabled = true;
    sendStatus.textContent = "در حال ارسال درخواست…";

    try {
      const response = await fetch("/api/send-to-owner", {
        method: "POST",
        cache: "no-store",
        credentials: "same-origin",
        headers: {
          "Accept": "application/json",
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ consent: true })
      });
      const data = await response.json();
      if (!response.ok || !data.ok) {
        throw new Error(data.message || "ارسال انجام نشد.");
      }
      reportSent = true;
      sendButton.querySelector("span").textContent = "ارسال با موفقیت انجام شد";
      sendStatus.textContent = data.message;
    } catch (error) {
      sendStatus.textContent = error.message || "ارسال ناموفق بود؛ دوباره تلاش کن.";
      sendButton.disabled = !sendConsent.checked || !currentIp;
    }
  }

  copyButton.addEventListener("click", copyIp);
  refreshButton.addEventListener("click", loadIp);
  sendConsent.addEventListener("change", () => {
    sendButton.disabled = !sendConsent.checked || !currentIp || reportSent;
    sendStatus.textContent = "";
  });
  sendButton.addEventListener("click", sendIpToOwner);
})();
