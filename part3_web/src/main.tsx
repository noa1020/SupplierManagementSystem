import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { OrdersPage } from "./pages/OrdersPage";
import "./styles.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <OrdersPage />
  </StrictMode>,
);
