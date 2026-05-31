import { useState } from 'react';
import { Bot, Check, ChevronDown, ChevronUp, RefreshCcw, Wand2, X } from 'lucide-react';

function ProposalRow({ proposal, busy, onAccept, onReject }) {
  const score = proposal?.proposal?.score ?? proposal?.score;
  const canAccept = proposal.status === 'draft' && proposal.image_category === 'positive';
  return (
    <div className="ai-proposal-row">
      <div>
        <strong>{proposal.prompt || 'No prompt'}</strong>
        <small>{proposal.filename} | {proposal.status}</small>
        <small>{score ? `Score ${Number(score).toFixed(3)}` : 'Score not available'}</small>
      </div>
      <div className="ai-proposal-actions">
        <button disabled={busy || !canAccept} onClick={() => onAccept(proposal.proposal_id)}>
          <Check size={14} /> Accept
        </button>
        <button disabled={busy || proposal.status === 'rejected'} onClick={() => onReject(proposal.proposal_id)}>
          <X size={14} /> Reject
        </button>
      </div>
    </div>
  );
}

export default function AiProposalPanel({
  image,
  config,
  queue,
  promptPlan,
  lastGenerateResult,
  showDinoBoxes,
  onToggleDinoBoxes,
  busy,
  onGenerate,
  onRefresh,
  onAccept,
  onAcceptAll,
  onReject,
  onRejectAll,
}) {
  const [showDinoDetails, setShowDinoDetails] = useState(false);
  const selectedProposals = image
    ? (queue?.proposals || []).filter((proposal) => proposal.filename === image.filename)
    : [];
  const activeDrafts = selectedProposals.filter((proposal) => ['draft', 'needs_review', 'refined'].includes(proposal.status));
  const selectedGroundingResult = image
    ? (lastGenerateResult?.grounding_results || []).find((result) => result.filename === image.filename)
    : null;
  const existingDinoDrafts = activeDrafts.filter((proposal) => proposal.grounding);
  const rawDinoCandidates = selectedGroundingResult?.raw_candidates || [];
  const dinoCandidates = selectedGroundingResult?.candidates || [];
  const dinoCount = selectedGroundingResult?.candidate_count_before_limit ?? existingDinoDrafts.length;
  const dinoRawCount = selectedGroundingResult?.raw_proposal_count;
  const prompts = promptPlan?.prompts || [];
  const grounding = config?.grounding;
  const thresholds = config?.thresholds || {};

  return (
    <section className="ai-proposal-panel">
      <div className="panel-title-row">
        <h2><Bot size={16} /> Draft controls</h2>
        <button disabled={busy} onClick={onRefresh}><RefreshCcw size={14} /> Refresh</button>
      </div>
      {image ? (
        <div className={activeDrafts.length ? 'ai-draft-count ok' : 'ai-draft-count'}>
          <strong>{activeDrafts.length}</strong>
          <span>{activeDrafts.length === 1 ? 'active draft for this image' : 'active drafts for this image'}</span>
        </div>
      ) : null}
      <p className="muted">GroundingDINO finds likely vape boxes, SAM2 turns them into draft masks, and COCO changes only after you accept a positive-image proposal.</p>

      <div className={grounding?.available ? 'ai-status ok' : 'ai-status warn'}>
        <strong>{grounding?.available ? 'Grounding ready' : 'Grounding not configured'}</strong>
        <span>{grounding?.message || 'Load a selected image to preview prompts.'}</span>
      </div>

      {image ? (
        <>
          <div className="prompt-chip-list">
            {prompts.length ? prompts.map((prompt) => <span key={prompt}>{prompt}</span>) : <span>No prompt plan loaded</span>}
          </div>
          <p className="muted compact-note">
            DINO min score: {thresholds.min_score ?? 'n/a'} · max boxes: {thresholds.max_boxes_per_image === 0 ? 'no limit' : thresholds.max_boxes_per_image ?? 'n/a'}
          </p>
          <button className="primary" disabled={busy || !image} onClick={onGenerate}>
            <Wand2 size={16} /> Generate draft proposals
          </button>
          <button
            className="primary"
            disabled={busy || activeDrafts.length === 0}
            onClick={() => onAcceptAll?.(activeDrafts.map((draft) => draft.proposal_id))}
          >
            <Check size={16} /> Accept all labels & next image
          </button>
          <button
            className="secondary danger-soft"
            disabled={busy || activeDrafts.length === 0}
            onClick={() => onRejectAll?.(activeDrafts.map((draft) => draft.proposal_id))}
          >
            <X size={15} /> Clear all drafts for this image
          </button>
          <button className="secondary ai-detail-toggle" disabled={!image} onClick={() => setShowDinoDetails((value) => !value)}>
            {showDinoDetails ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
            {showDinoDetails ? 'Hide DINO details' : 'Show DINO details'}
          </button>
          <label className="inline-toggle ai-dino-toggle">
            <input
              type="checkbox"
              checked={Boolean(showDinoBoxes)}
              onChange={(event) => onToggleDinoBoxes?.(event.target.checked)}
            />
            <span>Show raw DINO boxes on image</span>
          </label>
          {showDinoDetails ? (
            <div className="ai-dino-details">
              <strong>Raw DINO proposals vs SAM2 drafts</strong>
              {selectedGroundingResult ? (
                <>
                  {typeof dinoRawCount === 'number' ? (
                    <span>DINO proposed {dinoRawCount} raw box{dinoRawCount === 1 ? '' : 'es'} at the base detector threshold.</span>
                  ) : null}
                  <span>{dinoCount} box candidate{dinoCount === 1 ? '' : 's'} passed the current min score.</span>
                  <span>{dinoCandidates.length} candidate{dinoCandidates.length === 1 ? '' : 's'} were sent to SAM2 and became blue draft masks.</span>
                  {rawDinoCandidates.length ? <small>Raw boxes are pink. Boxes below min score are labelled raw-low.</small> : null}
                  {rawDinoCandidates.map((candidate, index) => (
                    <small key={`raw-${candidate.prompt}-${index}`}>
                      raw #{index + 1} {candidate.prompt} · score {Number(candidate.score || 0).toFixed(3)}
                      {candidate.passes_min_score === false ? ' · below min score' : ''}
                    </small>
                  ))}
                  {dinoCandidates.map((candidate, index) => (
                    <small key={`sam-${candidate.prompt}-${index}`}>
                      SAM2 #{index + 1} {candidate.prompt} · DINO score {Number(candidate.score || 0).toFixed(3)}
                    </small>
                  ))}
                </>
              ) : existingDinoDrafts.length ? (
                <>
                  <span>Last generation details are not in browser state, but this image has {existingDinoDrafts.length} active DINO/SAM2 draft{existingDinoDrafts.length === 1 ? '' : 's'}.</span>
                  {existingDinoDrafts.map((draft, index) => (
                    <small key={draft.proposal_id}>
                      #{index + 1} {draft.prompt} · DINO {Number(draft.grounding_score || 0).toFixed(3)} · SAM2 {Number(draft?.proposal?.score || 0).toFixed(3)}
                    </small>
                  ))}
                </>
              ) : (
                <span>No DINO details for this image yet. Generate draft proposals first.</span>
              )}
            </div>
          ) : null}
          <p className="muted">Runs on curated positives only. Hard negatives stay unlabelled for later model training and false-positive testing.</p>
        </>
      ) : (
        <p className="muted">Select one curated positive image to preview proposal prompts.</p>
      )}

      <div className="ai-proposal-list">
        <h2>Selected Image Drafts</h2>
        {selectedProposals.length === 0 ? <p className="muted">No draft proposals for this image yet.</p> : null}
        {selectedProposals.map((proposal) => (
          <ProposalRow
            key={proposal.proposal_id}
            proposal={proposal}
            busy={busy}
            onAccept={onAccept}
            onReject={onReject}
          />
        ))}
      </div>
    </section>
  );
}
