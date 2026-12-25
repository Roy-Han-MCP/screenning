import React from "react";
import { createRoot } from "react-dom/client";
import { ReportContent } from "./ReportContent.jsx";
import data from "./data.json";
import "./report.css";

document.title = data.meta.title;
createRoot(document.getElementById("root")).render(<ReportContent data={data} />);
