# Controlled real-document intake

## Current corpus status

- 60 public redacted/transformed case fixtures (RWD-EXIM-002 through RWD-EXIM-061) are registered in `ingestion_manifest.json`, covering source packets from November 2021 through November 2026.
- Together with RWD-EXIM-001 in the flagship repository, the cross-repository intake register tracks 61 provisional case records.
- The corpus includes positive reconciliations, missing-document cases, cross-reference conflicts, template contamination, stale spreadsheet tabs, cumulative authorization/LC utilization checks, and certificate/LC discrepancies.
- Automated test counts and pass/fail status are not treated as fixed corpus facts; consult the repositories' current GitHub Actions runs for the latest CI evidence.
- These are document-supported provisional cases, not expert-adjudicated gold labels. A customs-clearance packet is not presumed to be the complete bank-negotiation set. Missing from one email means not observed in that packet, not absent from the wider transaction.
- Public case values are transformed and pseudonymized; raw source documents and sensitive party/bank identifiers are not committed.

The first inspected source packet is a real export transaction retrieved from the authorized operational mailbox. Seven attached PDFs were opened and reviewed, including scanned page images: documentary credit, commercial invoice, packing list, truck receipt, health certificate, proforma invoice and DGFT export authorization. A second shipment email in the same LC series was also checked to reconcile cumulative licence usage.

**No raw PDFs, party names, addresses, bank/tax identifiers, account numbers, contact details or original document numbers are committed.** The public JSON fixture uses consistently transformed values and pseudonymous identifiers. It preserves the arithmetic relationships and document-form issue without reproducing the commercial record.

## First adjudication findings (provisional, not gold)

1. Invoice arithmetic and packing arithmetic reconcile: two bag-weight groups sum to the stated net weight; the gross weight is consistent with per-bag tare.
2. Goods value plus freight equals the invoice total; rates and HS code agree with the LC/proforma.
3. Two partial-shipment emails in the same LC series report quantities whose sum equals the cumulative quantity-used figure printed on the export authorization. This is a cross-email / licence-ledger consistency check, not proof that the government licence ledger itself is authentic.
4. The inspected truck receipt is marked **NON-NEGOTIABLE COPY**, while the LC requires a clean truck receipt drawn or endorsed to the order of the issuing bank. This is a material documentary-form discrepancy in the inspected copy. A separate compliant original may exist outside the inspected packet; that has not been established.
5. The health certificate is signed/stamped by a surveyor/loss assessor and carries an “approved by government” statement. The LC requires a government or competent-authority health certificate. The issuer's authority must be independently verified; the image alone does not establish that status.
6. Several other LC-required documents/certificates were not among the seven inspected attachments. Treat this as **not observed in this email packet**, not proof they are absent from the full transaction record.

The source packet is therefore **not labelled gold**. The current label is a document-supported provisional review. Domain-expert adjudication and locating the original truck receipt / remaining required documents are needed before upgrading it.

## What the public fixture is for

- Regression tests for arithmetic, cross-document consistency and document-form mismatch.
- Testing abstention/escalation when a critical original is not evidenced.
- Testing that OCR extraction and field agreement do not imply documentary compliance.
- Exercising cross-email cumulative authorization reconciliation.

It is not a public release of the source transaction, a representative benchmark, or evidence of production performance.


## Additional inspected packets

- `rwd_exim_002_redacted.json`: earlier partial shipment with a non-negotiable truck-receipt copy and an issuer-authority question.
- `rwd_exim_003_redacted.json`: amended LC, invoice/packing arithmetic, truck receipt, phytosanitary/radiation/health certificates. It records two important evidence-gating cases: **“not above 50 Bq/kg” does not prove the LC's strict “less than 50 Bq/kg” requirement**, and three certificates from the same issuer must be treated as one correlated issuer cluster rather than three independent verifiers. The shipment date is after the original deadline but within the amendment's revised window.


**Additional high-severity finding in case RWD-EXIM-003:** the attached DGFT authorization states a six-month validity ending 07/03/2026; the shipment invoice dated 27/08/2026 cites the same authorization but states validity through 07/09/2026. The attached amendment adds the buyer but does not extend validity. The PDF also displays “Signature Not Verified” and contains no embedded PDF digital signature. This is an unresolved authorization-validity/authenticity conflict, not a forgery finding: a separate extension or official verification record may exist outside the inspected packet. The case is blocked from a compliance pass until that evidence is located and verified.


DGFT authenticity verification is available through the official UDIN service. The authorization's QR code decodes to a DGFT download endpoint, but the electronic original was not retrieved and compared in this review. DGFT Trade Notice 09/2024-25 states that stakeholders can enter the UDIN through **DGFT → Services → Info for Customs Authorities → Verify UDIN**, without login credentials, and compare the downloaded electronic document with the paper copy: [official notice PDF](https://apeda.gov.in/sites/default/files/dgft_trade_notice/Trade_Notice_09_2024_25.pdf). Until that comparison is completed, the authorization is not treated as authenticated. The targeted mailbox search found no matching post-expiry extension message, but that is not proof no extension exists elsewhere.


- `rwd_exim_004_redacted.json`: December 2024 two-shipment/working-workbook case. Invoice/packing arithmetic and cumulative authorization usage reconcile, but the 11-tab workbook mixes two LC references, contains a packing-list tab for a different exporter, retains an older proforma reference, and has `#REF!` cells in the T.R.1 sheet. The separate truck-receipt DOCX also says **NON-NEGOTIABLE COPY**. The actual bank-issued LC for the invoice's newer reference was not attached, so the authoritative LC cannot be decided from this packet alone.


- `rwd_exim_005_redacted.json`: November 2022 packet with the original four-page documentary credit, invoice, packing list, non-negotiable truck-receipt copy, health/phyto/radiation certificates, FIEO certificate of origin, proforma and a customs LEO record. The LC expressly requires Cs-137 **less than 50 Bq/kg**; the radiation certificate says only **not above 50 Bq/kg** and gives no measured value. Three certificates share one issuer. The related invoice sequence has now been extended through invoices 064–067. Invoice 065 contains a 0.29 MT transformed cumulative-authorization outlier relative to the preceding invoice; invoices 066 and 067 then reconcile to the sequential arithmetic. The cause remains unassigned pending the complete authorization ledger and any omitted shipment/adjustment. The original truck receipt is not in the inspected packet; the LC requires one original plus three non-negotiable copies, so the supplied copy is not itself treated as a failure.


- `rwd_exim_006_redacted.json`: December 2021–February 2022 three-partial-shipment series under one USD 62,000 documentary credit. The transformed shipments total 99.6625 MT and USD 6,179.075 against transformed base limits of 100 MT and USD 6,200, within the stated tolerance. Customs shipping-bill/LEO records were found for invoices 006 and 007, not invoice 005. All three inspected truck receipts are marked NON-NEGOTIABLE COPY; all three attached certificates of origin are marked DRAFT. Phytosanitary/fumigation documents share a surveyor/loss-assessor issuer whose competent-authority status remains unverified. The radiation result is below 10 Bq/kg, but the reviewed credit does not require a radiation certificate. Four supplier purchase bills reconcile to the 40 MT invoice 006. The case remains provisional and not gold-labelled.


- `rwd_exim_007_redacted.json`: Two December 2021 Bangladeshi jute-bag import lots. Invoice, packing list, truck challan, SAFTA certificate, Bangladesh export entry and Indian Bill of Entry agree on each lot's quantity, gross/net weights and invoice value. Government jute laboratory oil-content reports are lot-specific (1.92% and 1.86% dry basis). Invoice/SAFTA HS code and Indian customs CTH differ in granularity and are flagged for classification review—not called misclassification. Customs payment and final out-of-charge evidence remain unresolved.


- `rwd_exim_008_redacted.json`: November 2021 wheat-bran shipments 153D and 153E, plus a separate 153C record from the RODTEP list. Invoice 153D's five-vehicle checklist is 15 kg above the invoice gross weight; 153E's two-vehicle checklist reconciles. The email subject says 153C while its attached PDF is 153E, and the RODTEP list independently identifies 153C under another shipping bill. The RODTEP pending status is preserved as a 20-Dec-2021 snapshot only.


- `rwd_exim_009_redacted.json`: November 2021 Indian-milling-wheat shipments 155C and 155D under a shared referenced credit. Invoice and packing-list arithmetic reconciles, and the 20-Dec-2021 RODTEP list records both shipping bills as Pending With Customs. Each attached export checklist is only page 1 of 2, and the credit copy is not present; aggregate credit utilization and full vehicle/package reconciliation remain undetermined.


- `rwd_exim_010_redacted.json`: December 2023 Janata Jute food-grade bag import. Invoice, packing list, truck challan, Bangladesh export entry and Indian Bill of Entry reconcile on 84 bales, 33,600 pieces, net/gross weights and USD value. The attached SAFTA certificate shows reference 11731, while the Bill of Entry Info Type field appears to show 11734; the eSANCHIT DRN is truncated. This is a potential reference mismatch, not proof of invalid origin. Customs payment/out-of-charge remains unobserved.


- `rwd_exim_011_redacted.json`: November 2022 GAA Trading / AYAZ wheat-bran shipment under LC 086322011248. Invoice, packing list, non-negotiable truck-receipt copy and FIEO CoO reconcile on 1,798 bags, 89.900 MT net, 90.2596 MT gross and USD 27,869 (all public figures consistently transformed). The LC requires Cs-137 strictly below 50 Bq/kg; the certificate says only “not above 50” and supplies no measured value. Three sanitary certificates share one private surveyor/engineer issuer whose authority is not established in this packet. The original truck receipt is not attached, and the export authorization usage/balance has a 4 kg arithmetic difference. Overall compliance is undetermined.


- `rwd_exim_012_redacted.json`: May 2026 AYAZ wheat-bran invoice MEC/002/2026-27, 1,760 bags, 86,240 kg net and 86,416 kg gross. Invoice, packing list and truck receipt reconcile; the revised PI and SWIFT Amendment 01 reconcile the unit-price change and amended LC total. However, the attached DGFT authorization and its amendment show validity only through 07-Mar-2026 while the invoice is dated 18-May-2026 and claims validity through 07-Sep-2026; the attached amendment adds buyers but does not extend validity. Authorization usage/balance has a 99.86 MT original arithmetic gap. The FIEO CoO matches shipment details but displays “Signature Not Verified”; QR verification remains open. The email identifies this as a customs-clearance set, not the complete negotiation set.


- `rwd_exim_013_redacted.json`: May 2026 AYAZ wheat-bran invoice MEC/003/2026-27, 1,640 bags, 82,000 kg net and 82,164 kg gross. Invoice, packing list, truck receipt and PI/LC rates reconcile. The invoice's authorization used/balance values are internally arithmetically consistent, but the claimed validity to 07-Sep-2026 conflicts with the attached authorization reviewed in linked case RWD-EXIM-012, which shows 07-Mar-2026. The used quantity increases by 81.900 MT from the preceding invoice 002 record while this shipment is 82.000 MT; no intervening ledger entry was located in the targeted search. This is an open ledger reconciliation, not an asserted violation.


- `rwd_exim_014_redacted.json`: October 2026 Vama Enterprises / AYAZ wheat-bran shipment VE/004/2026-27. The mixed 50 kg and 37 kg bag counts reconcile to 149,900 kg net and 150,270 kg gross; invoice, packing list and truck receipt match. The original MT700 ACK is USD 152,500 / 500,000 kg, while the revised PI is USD 160,125 / 525,000 kg; the email and invoice refer to Amendment 01 dated 11-Oct-2026, but the MT707 itself is not attached. The attached DGFT authorization 0151031868 is dated 25-Mar-2026 and valid only through 25-Sep-2026, before the invoice date 12-Oct-2026; the invoice instead claims validity to 25-Mar-2027. Its printed used/balance figures do sum to 1,000 MT. Overall compliance remains undetermined.


- `rwd_exim_015_redacted.json`: November 2026 Muddassir chick-pea-bran shipment TOGE/003/2026-27. Invoice, packing list, truck receipt, PI and MT700 reconcile on 2,400 bags, 60,000 kg net, 60,240 kg gross, USD 25,800 goods plus USD 300 freight, total USD 26,100. The truck receipt cites PI TOGE/P/013/26-27 dated 19-Nov-2026, not the later commercial invoice number; this is correct document-type referencing, not a mismatch. The receipt is a non-negotiable copy while the LC requires the original. Full LC certificates and customs evidence are not present in this customs-clearance packet.


- `rwd_exim_016_redacted.json`: December 2025 AYAZ wheat-bran invoice MEC/009/2025-26, 1,500 bags, 75,000 kg net and 75,150 kg gross. Invoice, packing list, truck receipt and PI/LC partial-shipment arithmetic reconcile. The original MT700 field 45A included an erroneous date 22-Nov-2025; a FIN799 correction dated 09-Dec-2025 explicitly deletes that date and has a network ACK. The DGFT authorization 0151027798 was valid through 07-Mar-2026 on this invoice date. The truck receipt supplied is a non-negotiable copy while the LC requires an original plus three copies; the remaining LC certificates are not in this customs-clearance packet.




- `rwd_exim_018_redacted.json`: 23-Dec-2024 AYAZ invoice 115. Invoice, signed packing list and non-negotiable truck receipt reconcile on 2,239 bags, 82,843 kg net and 83,066.90 kg gross, with USD 31,066.13 goods plus USD 414.21 freight. The email body lists five attachments but only three were attached; the LC and PI copies were not found. Its DGFT authorization usage figure advances by exactly 82.843 MT in invoice 120 six days later, matching this shipment.


- `rwd_exim_019_redacted.json`: December 2021 AYAZ wheat-bran shipment. Invoice, packing list, truck receipt, phytosanitary, radiation and fumigation certificates support GTE/005/2021-22 and 59.385 MT. The attached CoO is marked DRAFT and instead names GTE/007/2021-22 dated 02-Feb-2022, 59.940 MT and 1,620 bags. Radiation report states Cs-134 and Cs-137 below 10 Bq/kg. This is a high-value real-source-derived document-consistency failure, not a gold label.


- `rwd_exim_020_redacted.json`: December 2022 wheat-bran invoice GTE/074/2022-23 cross-checked against LEO shipping bill 6478820. Both show 1,918 packages and 71,349.6 kg gross; invoice arithmetic also reconciles. The invoice references truck receipt 218517, but the standalone receipt was not attached to the retrieved email. The export authorization is only a printed invoice reference pending original-licence verification.


- `rwd_exim_021_redacted.json`: December 2022 wheat-bran invoice GTE/075/2022-23 cross-checked against LEO shipping bill 6539102 and a five-truck export checklist. Invoice and LEO agree on 3,081 bags and 114,613.2 kg gross. The five vehicle allocations sum exactly to both totals. Individual vehicle receipts and full LC negotiation evidence were not in the retrieved email.


- `rwd_exim_022_redacted.json`: March 2023 AYAZ wheat-bran packet. Invoice, packing list, LC FIN 700, PI and transport receipt reconcile on 2,700 bags, 99,900 kg net, 100,035 kg gross and USD 33,966 invoice value against a USD 34,000 credit. Partial shipments are allowed. The transport receipt is a consignee copy; final bank-presentation compliance is not determined.


- `rwd_exim_023_redacted.json`: December 2023 wheat-bran invoice EXP/23/16 and LEO shipping bill 5779538. Both agree on 4,050 bags and 150,053 kg gross. Six vehicle allocations (675 bags each) sum exactly to the invoice/LEO package count and gross weight. The LC and amendment are referenced but were not attached to the retrieved email.


- `rwd_exim_017_redacted.json`: 29-Dec-2024 AYAZ invoice 120 workbook and separate truck-receipt DOCX. Current invoice/packing arithmetic is correct for 1,000 bags and USD 19,000, but the workbook is not a safe final packet: invoice/packing reference LC 012204, the LC worksheet and certificate tabs reference LC 012162, and the embedded truck-receipt tab contains an older LC 010632 and PI. The separate DOCX contains a blank non-negotiable receipt form. The T.R.1 tab carries stale bank-branch/notify-party data; PHYTO/HEALTH/RADIATION/FUMIGATION tabs are unsigned, lack issuer details and reference the older LC; a duplicate packing-list tab contains unrelated company data and broken formulas. The invoice and current packing list are unsigned duplicate copies. The authorization ledger itself is arithmetically consistent and valid on the invoice date.
