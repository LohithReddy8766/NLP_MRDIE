import { Route, Routes } from "react-router-dom";

import AppLayout from "./layouts/AppLayout";
import AssistantPage from "./pages/AssistantPage";
import ComparePage from "./pages/ComparePage";
import DashboardPage from "./pages/DashboardPage";
import GapsPage from "./pages/GapsPage";
import GraphPage from "./pages/GraphPage";
import ImageExplorerPage from "./pages/ImageExplorerPage";
import LibraryPage from "./pages/LibraryPage";
import PaperDetailPage from "./pages/PaperDetailPage";
import SearchPage from "./pages/SearchPage";
import SettingsPage from "./pages/SettingsPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="search" element={<SearchPage />} />
        <Route path="papers/:paperId" element={<PaperDetailPage />} />
        <Route path="image" element={<ImageExplorerPage />} />
        <Route path="assistant" element={<AssistantPage />} />
        <Route path="compare" element={<ComparePage />} />
        <Route path="graph" element={<GraphPage />} />
        <Route path="gaps" element={<GapsPage />} />
        <Route path="library" element={<LibraryPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}
