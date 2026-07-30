import { FormEvent, useEffect, useState } from "react";
import { ApiError, ComplianceNotice, submitComplianceNotice } from "../api";

export function ComplianceNoticePanel({
  notice,
  tenantId,
  apiKey,
  onRecorded,
}: {
  notice: ComplianceNotice | null;
  tenantId: string;
  apiKey: string;
  onRecorded: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const [noticeText, setNoticeText] = useState("");
  const [repsConsulted, setRepsConsulted] = useState(false);
  const [consultationDate, setConsultationDate] = useState("");
  const [acknowledgedBy, setAcknowledgedBy] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const showForm = editing || notice === null;

  // `notice` loads asynchronously after mount; sync the form fields to it
  // whenever the form becomes (or stays) visible, not just once at mount.
  useEffect(() => {
    if (showForm) {
      setNoticeText(notice?.notice_text ?? "");
      setRepsConsulted(notice?.employee_reps_consulted ?? false);
      setConsultationDate(notice?.consultation_date ?? "");
      setAcknowledgedBy(notice?.acknowledged_by ?? "");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [notice, showForm]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setFormError(null);
    try {
      await submitComplianceNotice(tenantId, apiKey, {
        notice_text: noticeText,
        employee_reps_consulted: repsConsulted,
        consultation_date: consultationDate || null,
        acknowledged_by: acknowledgedBy,
      });
      setEditing(false);
      onRecorded();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not save the compliance notice.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!showForm && notice) {
    return (
      <section className="panel compliance-notice-panel compliance-notice-panel-recorded">
        <div>
          <h2 className="panel-title">Employee notice &amp; consultation</h2>
          <p className="compliance-notice-summary">
            Recorded — {notice.employee_reps_consulted ? "employee representatives consulted" : "no consultation recorded"}
            {notice.consultation_date ? ` on ${notice.consultation_date}` : ""}, acknowledged by {notice.acknowledged_by}.
          </p>
        </div>
        <button type="button" className="button-ghost" onClick={() => setEditing(true)}>
          Update
        </button>
      </section>
    );
  }

  return (
    <section className="panel compliance-notice-panel">
      <h2 className="panel-title">Employee notice &amp; consultation</h2>
      <p className="compliance-notice-hint">
        Norwegian law (Arbeidsmiljøloven §9-1/9-2) requires informing, and for control measures
        consulting, employee representatives before deploying a tool like this. Record that here —
        scanning is disabled until you do.
      </p>
      <form onSubmit={handleSubmit} className="compliance-notice-form">
        <label>
          Notice text
          <textarea
            value={noticeText}
            onChange={(e) => setNoticeText(e.target.value)}
            placeholder="How and when employees were informed"
            required
          />
        </label>
        <label className="compliance-notice-checkbox">
          <input
            type="checkbox"
            checked={repsConsulted}
            onChange={(e) => setRepsConsulted(e.target.checked)}
          />
          Employee representatives were consulted
        </label>
        <div className="detail-form-fields">
          <label>
            Consultation date
            <input type="date" value={consultationDate} onChange={(e) => setConsultationDate(e.target.value)} />
          </label>
          <label>
            Acknowledged by
            <input
              value={acknowledgedBy}
              onChange={(e) => setAcknowledgedBy(e.target.value)}
              placeholder="hr@acme.example"
              required
            />
          </label>
          <button type="submit" disabled={submitting}>
            {submitting ? "Saving…" : "Save notice"}
          </button>
        </div>
        {formError && (
          <p className="error-banner" role="alert">
            {formError}
          </p>
        )}
      </form>
    </section>
  );
}
