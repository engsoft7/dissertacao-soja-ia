import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";
import "./mobile.css";

if ("serviceWorker" in navigator && import.meta.env.PROD) {
  let recarregando = false;
  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (recarregando) return;
    recarregando = true;
    window.location.reload();
  });

  window.addEventListener("load", async () => {
    try {
      const registro = await navigator.serviceWorker.register("/sw.js", {
        scope: "/",
        updateViaCache: "none"
      });
      await registro.update();
      // Mantém abas abertas atualizadas sem depender de o usuário limpar o cache.
      window.setInterval(() => {
        void registro.update().catch(() => {});
      }, 15 * 60 * 1000);
    } catch (error) {
      console.warn("Não foi possível registrar o modo instalável:", error);
    }
  });
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode><App /></React.StrictMode>
);
