import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { OverviewPage } from "./pages/OverviewPage";
import { UploadPage } from "./pages/UploadPage";
import { QualityPage } from "./pages/QualityPage";
import { MonitoringPage } from "./pages/MonitoringPage";
import { InsightsPage } from "./pages/InsightsPage";
import { RunDetailPage } from "./pages/RunDetailPage";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route path="upload" element={<UploadPage />} />
          <Route path="quality" element={<QualityPage />} />
          <Route path="monitoring" element={<MonitoringPage />} />
          <Route path="insights" element={<InsightsPage />} />
          <Route path="runs/:runId" element={<RunDetailPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
