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

  async function copyIp() {
    if (!currentIp) return;
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(currentIp);
      } else {
        const field = document.createElement("textarea");
        field.value = currentIp;
        field.setAttribute("readonly", "");
        field.style.position = "fixed";
        field.style.opacity = "0";
        document.body.appendChild(field);
        field.select();
        const copied = document.execCommand("copy");
        field.remove();
        if (!copied) throw new Error("کپی خودکار پشتیبانی نمی‌شود؛ آی‌پی را دستی انتخاب کن.");
      }
      statusNode.textContent = "آی‌پی با موفقیت کپی شد.";
    } catch (error) {
      statusNode.textContent = error.message || "کپی انجام نشد.";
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
