# Agensi listing drafts · 1.0.0

## Nova Lite

**Summary** Check one practical question with a short evidence brief and a concrete follow-up.

### About this skill

Turn a question that could change a decision into a brief someone else can verify. The workflow works with public pages or passages you already have. It is useful for solo operators who need to check a requirement, project leads deciding what to verify before a review, and analysts preparing a first brief.

- Frames the decision and identifies the evidence that could change it.
- Organizes the source passages by stable ID, flags missing or stale dates, and collapses repeated copies of the same passage.
- Presents the answer, supporting sources, limits and one next check. If there is no usable source, it returns a research checklist.

Try “Do we need to connect a payout method to publish a free Agensi listing? Show what might change that answer.”

**See it in action** On December 10, 2026, the local evidence helper read the supplied public pricing excerpt “No payout method needed.” It returned the evidence record `pricing` and retained the original source URL `https://www.agensi.io/docs/pricing-your-skill`. The same run marked `pricing` as undated for publication. The brief can answer the free-listing question with the published wording while asking the buyer to recheck when moving to a paid listing. The example uses a source read for the demonstration and makes no paid tool call.

**Known limitations** The workflow is designed for a compact decision, and evidence dates or page contents can change. When browsing is unavailable, provide relevant excerpts and their source details. The helper validates evidence records. The agent interprets whether the passages answer the question.

**FAQ** Can I use it without Python? Yes, the agent can follow the brief manually and say which checks it performed without the helper.

**Suggested listing price** Free.

## Nova Deep Research

**Summary** Build a multi-source research brief that keeps its source passages and unresolved claims visible.

### About this skill

Give a business or technical question to an agent that can read public sources, or supply a source packet. The workflow splits the question into findings you can verify, collects evidence and produces a report with the ledger available for follow-up work. It serves analysts, founders doing due diligence and technical teams evaluating options.

- Prioritizes original source material and records what was actually opened and when.
- Deduplicates identical passages, preserves distinct evidence from the same page, and flags undated or potentially stale records.
- Keeps conflicting evidence and missing answers in the brief. Stable evidence records can flow into a claim audit or executive memo.

Try “What are Agensi's upload and delivery file limits? Explain why a valid ZIP could still omit files from the agent's view.”

**See it in action** The public documentation packet had three input records: a website upload rule, an agent delivery rule, and a tracked copy of the website upload rule. The local helper kept two entries and returned `{"id":"copy","kept_id":"packaging"}`. The remaining evidence distinguished the 1,000-file website upload limit from the buyer-agent delivery cap of 200 additional text files and a listing-wide character limit. Both source IDs were flagged as undated for publication. The source ledger retained the passages, URLs and retrieval date for a reviewer.

**Known limitations** Live research uses available host browsing or approved Agensi tools. Paywalled or unavailable text stays unresolved. The ledger records evidence and checks dates. It cannot determine the truth of a claim without a source and an agent's analysis.

**FAQ** Can I carry evidence into a later report? Yes. Keep each record's ID, URL, dates and exact excerpt together as part of the work output.

**Suggested listing price** $5 one-time.

## Nova Market Intelligence

**Summary** Compare products or competitors with traceable prices, clear units and visible data gaps.

### About this skill

Build a comparison matrix for a product decision. Set the geography, date, measurement and pricing basis. Collect those details from accessible sources, then sort comparable values into the same group. It suits product managers preparing a launch, founders studying alternatives and teams developing a pricing proposal.

- Groups data by metric, unit and comparison basis so a one-time fee and a recurring subscription remain distinct.
- Carries the evidence ID with each entry and separates observed values from estimates and interpretations.
- Surfaces missing or conflicting data for review before producing positioning or opportunity observations.

Try “Compare the one-time prices of two marketplace research skills and show the evidence behind each number.”

**See it in action** The local comparator returned one group for `Listed product price`, with `USD` and `one-time listing price` as the comparison labels. The group included $3 for Deep Research: Cited, Cross-Checked Reports and $4.99 for SourceCheck Research Briefs. Both entries were marked `observed`, linked to their own evidence ID, and dated December 10, 2026. A recurring price would form a different group. Listed fees can change, so reconfirm them before making any purchase or pricing decision.

**Known limitations** The comparison uses public or supplied data. Product tiers, local taxes and commercial terms need comparable evidence. Estimates require a stated basis and should be treated as estimates in the report.

**FAQ** Does the skill estimate competitor revenue automatically? It can organize evidence and estimates you provide or authorize it to research. It will report an evidence gap where there is no reliable basis.

**Suggested listing price** $9 one-time.

## Nova Outreach Intelligence

**Summary** Turn public business evidence into a scored prospect shortlist and personal drafts for review.

### About this skill

Define the qualities that make an organization a good fit. Start with a list of company domains or ask the host to look for public business sources within the approved scope. Review the qualification output before drafting. The workflow suits founders, partnerships teams and account researchers who need a short, explainable list for individual review.

- Scores organizations against a weighted rubric and deduplicates repeated company domains.
- Preserves the source evidence used for a draft and exposes missing or unverified contact data.
- Creates first-touch or follow-up drafts with a supplied offer and call to action. Prior-used keys can suppress duplicate drafts at the chosen stage.

Try “Score The Carpentries for researcher-training fit, then draft an example note without collecting an address or sending anything.”

**See it in action** The packaged helper combined `carpentries.org` and `CARPENTRIES.ORG` into one organization. The training criterion contributed three out of five possible points, resulting in a score of 60 out of 100. Available budget remained unconfirmed. The draft helper returned `status: draft`, subject “A question for The Carpentries,” and evidence ID `skills`. The proposed note opened with an observation from the organization's public About page. It then offered to share a short training exercise and asked whether the organization would review it. The example used a demo sender, required no contact address and sent no message.

**Known limitations** Contact availability varies by organization and tool permissions. Work-email verification, where available, requires permission to submit an existing work address to the chosen tool. Drafts stay in the user's review. The workflow does not deliver messages, propose guessed addresses or run bulk campaigns.

**FAQ** Can I qualify a list I already have? Yes. Provide domains, evidence for the criteria and the weights. Live discovery is optional for supplied inputs.

**Suggested listing price** $12 one-time.

## Nova Intelligence Suite

**Summary** Move from a research question to checked claims, decision reports and briefings with reusable evidence.

### About this skill

Use the ten available skills for a staged research or business workflow. Begin with a dependency plan or choose a specific task. Pass the evidence to the next step and save authorized outputs where the team can resume work. The suite suits small product, research and strategy teams that reuse findings across reports and reviews.

- Organizes approved work into tasks with dependencies, checkpoints and a finite execution budget.
- Uses evidence ledgers for research, claim checks, document passages and bounded context selection. Market comparisons and lead qualification can use the same source references.
- Prepares a cited executive memo, risk register or briefing script. Leads can flow into review-only outreach drafts. Audio rendering is optional and requires an available approved voice tool.

Try “Verify two claims about our package limits, turn the result into a decision memo, and write a narration under 75 words.”

**See it in action** A local run checked an upload claim against two official documentation passages. It labeled the 1,000-file website cap `supported` and the claim that buyers receive all 1,000 files `contradicted`. The resulting decision memo preserved the `packaging` and `delivery` IDs, the source URLs and an uncertainty note. The voice helper carried those IDs into a text script and stayed within the 75-word budget. A checkpoint with the verification step complete made the memo the next ready task with one call remaining.

**Known limitations** Live discovery, contact verification and audio depend on host capabilities and approved connections. The document helper directly reads text, Markdown, CSV and JSON inputs. Provide an authorized extraction for formats the host can read. Context selection uses a byte budget and does not guarantee model-token savings or source correctness.

**FAQ** Does the suite keep running after I close the agent? Background execution and persistence depend on the host. Preserve the checkpoint and resume outstanding work after reopening the authorized artifacts.

**Suggested listing price** $29 one-time.

## Shared installation, permissions and support copy

Connect an agent that supports Agensi skill delivery, sign in, then name the listing and provide the task. For automated checks, the host must be able to run a standalone Python 3.11+ script with JSON input. When the tool or permissions are unavailable, provide public or authorized excerpts to the agent for a text workflow. Live search and file readers depend on the host. Current host compatibility should be confirmed on the listing before purchase.

The packaged scripts work on the supplied data in the buyer's session. An optional hosted tool sends approved input to Agensi and its provider for processing. The workflow checks permission before sending private input and asks for approval of the exact quote before a paid run. Choose the local text workflow when data must stay in the buyer's host. All outreach drafts and generated files remain subject to the buyer's host permissions. Tool errors and refusals appear in the result.

For source questions, try a short example with public passages and dates. For a script error, include the named field and error code without sharing private records. If a connected tool is missing, ask the agent to use supplied evidence or return the available text output. For support, use the Agensi listing's creator contact and include the listing version and a reproducible, redacted example.

**Version and changelog** `1.0.0` introduces the listed workflows and version-1 structured evidence handoffs. The skill files include the existing MIT notice. Tool charges are separate from a listing purchase.
