(function () {
  if (!("serviceWorker" in navigator)) return;
  const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || "";
  const post = (url, sub) => fetch(url, {
    method: "POST", credentials: "same-origin",
    headers: {"Content-Type": "application/json", "X-CSRFToken": csrf()},
    body: JSON.stringify(sub.toJSON()),
  });
  const chave = (b64) => {
    const p = "=".repeat((4 - b64.length % 4) % 4);
    return Uint8Array.from(atob((b64 + p).replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
  };
  navigator.serviceWorker.register("/sw.js", {scope: "/"}).then(async (reg) => {
    if (!("PushManager" in window)) return;
    const sub = await reg.pushManager.getSubscription();
    // reenvia sempre: reatribui o aparelho a quem está logado e recria linha apagada no servidor
    if (sub && Notification.permission === "granted") { post("/push/inscrever/", sub); return; }
    const btn = document.getElementById("ativar-avisos");
    if (!btn) return;
    btn.hidden = false;
    btn.onclick = async () => {
      if (await Notification.requestPermission() !== "granted") return;
      const nova = await reg.pushManager.subscribe({userVisibleOnly: true, applicationServerKey: chave(btn.dataset.chave)});
      if ((await post("/push/inscrever/", nova)).ok) btn.hidden = true;
    };
  });
})();
