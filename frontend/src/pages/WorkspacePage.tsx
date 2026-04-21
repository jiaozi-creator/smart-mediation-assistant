import { useState } from "react";
import CaseForm from "@/components/CaseForm";
import HistoryPanel from "@/components/HistoryPanel";
import MockCaseList from "@/components/MockCaseList";
import ResultPanel from "@/components/ResultPanel";
import type { CaseItem, HistoryItem, MediationRequest, MediationResponse } from "@/types/mediation";
import { useCaseHistory } from "@/hooks/useCaseHistory";

export default function WorkspacePage() {
  const [result, setResult] = useState<MediationResponse | null>(null);
  const [draftCase, setDraftCase] = useState<CaseItem | null>(null);
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const { history, pushHistory, clearHistory } = useCaseHistory();

  function handleResult(response: MediationResponse, request: MediationRequest) {
    setResult(response);
    pushHistory(request, response);
  }

  function handleReuseHistory(item: HistoryItem) {
    setDraftCase({
      id: item.response.case_id || `history-${item.created_at}`,
      description: item.request.description,
      party_a: item.request.party_a,
      party_b: item.request.party_b,
      dispute_type: item.response.dispute_type,
      status: "历史记录",
      date: item.created_at.slice(0, 10),
    });
    setSelectedCaseId(item.response.case_id || null);
    setResult(item.response);
  }

  return (
    <main className="layout-grid">
      <div className="left-column">
        <CaseForm
          draftCase={draftCase}
          onResult={handleResult}
          onBusyChange={setBusy}
          onResetDraft={() => {
            setDraftCase(null);
            setSelectedCaseId(null);
          }}
        />
        <MockCaseList
          selectedCaseId={selectedCaseId}
          onSelectCase={(item) => {
            setDraftCase(item);
            setSelectedCaseId(item.id);
          }}
          onResult={handleResult}
          onBusyChange={setBusy}
        />
      </div>
      <div className="left-column">
        <ResultPanel result={result} busy={busy} selectedCaseId={selectedCaseId} />
        <HistoryPanel history={history} onReuse={handleReuseHistory} onClear={clearHistory} />
      </div>
    </main>
  );
}
