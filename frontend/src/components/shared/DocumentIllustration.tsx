import { Check, FileText } from "lucide-react";

export function DocumentIllustration() {
  return (
    <div className="df-document-art" aria-hidden="true">
      <div className="df-document-sheet df-document-sheet-back" />
      <div className="df-document-sheet df-document-sheet-middle" />
      <div className="df-document-sheet df-document-sheet-front">
        <FileText className="size-7" />
        <span />
        <span />
        <span />
      </div>
      <div className="df-document-check">
        <Check className="size-5" strokeWidth={2.5} />
      </div>
    </div>
  );
}
