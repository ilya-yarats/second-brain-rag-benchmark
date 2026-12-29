# Benchmark results

60 answerable questions · 12 abstention checks · 60 linked notes

## Retrieval

| Method | Hit@1 | Hit@5 | All@5 | Recall@5 | MRR | nDCG@5 | p50 ms | p95 ms |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| logtf | 70.0% | 96.7% | 91.7% | 94.2% | 0.821 | 0.829 | 0.107 | 0.152 |
| bm25 | 76.7% | 96.7% | 95.0% | 95.8% | 0.855 | 0.873 | 0.126 | 0.180 |
| weighted | 53.3% | 93.3% | 80.0% | 86.7% | 0.698 | 0.704 | 0.433 | 0.624 |
| linked | 48.3% | 88.3% | 76.7% | 82.5% | 0.668 | 0.682 | 0.448 | 0.631 |
| dense | 83.3% | 100.0% | 95.0% | 97.5% | 0.907 | 0.898 | 6.990 | 9.690 |
| fusion | 76.7% | 100.0% | 98.3% | 99.2% | 0.874 | 0.896 | 7.120 | 9.573 |
| graph_fusion | 83.3% | 100.0% | 98.3% | 99.2% | 0.902 | 0.906 | 7.681 | 10.302 |

## Complete evidence in the first five notes by question type

| Method | Direct (12) | Paraphrase (24) | Conflict (12) | Bridge (12) |
|:--|--:|--:|--:|--:|
| logtf | 100.0% | 91.7% | 100.0% | 75.0% |
| bm25 | 100.0% | 91.7% | 100.0% | 91.7% |
| weighted | 100.0% | 87.5% | 100.0% | 25.0% |
| linked | 100.0% | 79.2% | 100.0% | 25.0% |
| dense | 100.0% | 100.0% | 100.0% | 75.0% |
| fusion | 100.0% | 100.0% | 100.0% | 91.7% |
| graph_fusion | 100.0% | 100.0% | 100.0% | 91.7% |

## Two-source questions by retrieval depth

All@k counts questions with both required notes in the first k results. These counts describe the saved rankings. The reader always received five notes.

| Method | All@2 | All@3 | All@5 |
|:--|--:|--:|--:|
| logtf | 5/12 | 5/12 | 9/12 |
| bm25 | 9/12 | 11/12 | 11/12 |
| weighted | 1/12 | 2/12 | 3/12 |
| linked | 2/12 | 3/12 | 3/12 |
| dense | 1/12 | 3/12 | 9/12 |
| fusion | 5/12 | 10/12 | 11/12 |
| graph_fusion | 3/12 | 4/12 | 11/12 |

## Local reader · Qwen2.5 1.5B Instruct, 4-bit

Answer match and citation completeness are independent checks on the same 60 questions. Answer match compares normalized text. Completeness requires every reference note, even if the answer differs or the reader cites extra notes. The exact set check also rejects extra or invalid citations. Strict pass requires an answer match and the exact set.

| Context | Answer match | All required notes cited | Exact citation set | Strict pass | Abstain | p50 ms | p95 ms |
|:--|--:|--:|--:|--:|--:|--:|--:|
| bm25 | 26/60 (43.3%) | 22/60 (36.7%) | 22/60 (36.7%) | 14/60 (23.3%) | 7/12 (58.3%) | 593.964 | 717.304 |
| graph_fusion | 26/60 (43.3%) | 22/60 (36.7%) | 22/60 (36.7%) | 16/60 (26.7%) | 8/12 (66.7%) | 587.882 | 666.885 |

## Integer spelling sensitivity

This separate check treats a leading English number word (zero through twenty or multiples of ten from thirty through ninety) like its digits. For numeric references it preserves signs, punctuation and units. Other references use the original text check. The exact citation check and all strict scores stay unchanged.

| Context | Text match | Text match with exact citations | Changed text matches |
|:--|--:|--:|:--|
| bm25 | 34/60 | 18/60 | a01, a04, b10, b13, c01, c04, c13, c19 |
| graph_fusion | 34/60 | 20/60 | a01, a04, b10, b13, c01, c04, c13, c19 |

## Paired differences

Percentage points. Percentile intervals resample 12 projects in pairs, 5,000 draws with seed 71. These describe sensitivity to this small fixture.

| Difference | Estimate | 95% interval |
|:--|--:|--:|
| linked minus weighted / hit1 | -5.0 | [-13.3, +3.3] |
| graph_fusion minus bm25 / complete5 | +3.3 | [+0.0, +8.3] |
| graph_fusion minus bm25 / grounded | +3.3 | [-3.3, +10.0] |

## Inspect each prediction

Numbers in brackets refer to the context list immediately to the left, starting at 1. For unanswerable questions only the pass column applies. It requires UNKNOWN without citations.

[Source notes](../data/notes.json) · [Questions and labels](../data/cases.json)

### a01 · direct

How far before the tightest bend is the first listening post at Cinder Loop?

Expected **eighteen metres** · Evidence A01

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A01, A03, A05, A04, B08 | 18 metres [1] | no | yes | no |
| graph_fusion | A01, A03, A04, A05, A11 | 18 metres [1] | no | yes | no |

### a02 · paraphrase

Which wheel shaft gets the triangular mark when Cinder Loop staff prepare a drawing?

Expected **leading axle** · Evidence A03

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A03, A04, A01, A05, A16 | Chalk triangle [1] | no | yes | no |
| graph_fusion | A03, A01, A04, A05, A07 | Cinder Loop staff mark the leading axle with a chalk triangle before sketching the wheel profiles. | no | no | no |

### a03 · paraphrase

What file holds the original wheel drawings near the machine tool at Cinder Loop?

Expected **blue folio** · Evidence A03

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A03, A01, C03, A05, A04 | Blue folio | yes | no | no |
| graph_fusion | A03, A01, A05, A04, A20 | blue folio | yes | no | no |

### a04 · conflict

How long does Cinder Loop currently keep raw audio from the bend?

Expected **thirty days** · Evidence A05

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A05, A04, A01, A03, C07 | 30 days [1] | no | yes | no |
| graph_fusion | A05, A04, A01, A03, C14 | 30 days [1] | no | yes | no |

### a05 · bridge

Which shed reviews a Cinder Loop recording with a sharp squeal on entry?

Expected **Juniper shed** · Evidence A01, A02

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A01, A03, A02, A05, A04 | Juniper shed [1] | yes | no | no |
| graph_fusion | A01, A04, A05, A03, A02 | Juniper shed [1] | yes | no | no |

### a06 · unanswerable

What sampling rate does the exit microphone at Cinder Loop use?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A01, A05, A04, A03, C09 | 88.2 kHz | — | — | no |
| graph_fusion | A01, A05, A04, A03, C13 | UNKNOWN | — | — | yes |

### a07 · direct

Which pier provides the view for boarding ramp photographs at Opal Narrows?

Expected **eastern pier** · Evidence A06

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A06, A10, A08, A09, A11 | eastern pier [1] | yes | yes | yes |
| graph_fusion | A06, A10, A08, A09, C03 | eastern pier [1] | yes | yes | yes |

### a08 · paraphrase

Where is the Opal Narrows tally device sheltered from wet weather?

Expected **old ticket booth** · Evidence A08

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A09, A06, A08, A10, A11 | orchard lane [4] | no | no | no |
| graph_fusion | A08, A09, A06, A10, A11 | old ticket booth [1] | yes | yes | yes |

### a09 · paraphrase

Which sailing brings the completed Opal Narrows passenger forms back?

Expected **last ferry** · Evidence A08

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A08, A09, A10, A06, A15 | UNKNOWN | no | no | no |
| graph_fusion | A08, A10, A06, A09, A07 | UNKNOWN | no | no | no |

### a10 · conflict

Which lane should cyclists queue in under the current Opal Narrows boarding plan?

Expected **orchard lane** · Evidence A10

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A10, A09, A06, A08, B18 | orchard lane [1] | yes | yes | yes |
| graph_fusion | A10, A09, A06, A08, B13 | orchard lane [1] | yes | yes | yes |

### a11 · bridge

Which locker receives a request for a gap in the rubber edging on the Opal Narrows ramp?

Expected **Willow locker** · Evidence A06, A07

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A06, A07, A09, A10, A08 | Willow | no | no | no |
| graph_fusion | A06, A09, A08, A10, A07 | Willow | no | no | no |

### a12 · unanswerable

What is the maximum number of cargo bikes allowed on an Opal Narrows crossing?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A10, A09, A06, C03, C18 | 8 | — | — | no |
| graph_fusion | A10, A09, A08, A06, C18 | 2 | — | — | no |

### a13 · direct

How many bands describe fog depth in the Thistle Shelf weather log?

Expected **three bands** · Evidence A11

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A11, A13, A15, A14, C13 | 3 | no | no | no |
| graph_fusion | A11, A13, A15, A14, B19 | 3 | no | no | no |

### a14 · paraphrase

What visual aid reveals distortion in new glazing on the Thistle Shelf cable cars?

Expected **striped card** · Evidence A13

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A13, A11, A15, A14, B19 | Striped card [1] | yes | yes | yes |
| graph_fusion | A13, A11, A15, A12, A14 | Striped card [1] | yes | yes | yes |

### a15 · paraphrase

What protects the Thistle Shelf window test pattern from bending in storage?

Expected **linen sleeve** · Evidence A13

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A13, A15, A14, A11, B18 | Mossrelay current retention policy [5] | no | no | no |
| graph_fusion | A13, A15, A14, A11, B19 | linen sleeve [1] | yes | yes | yes |

### a16 · conflict

What is the current interval between cabin window washes at Thistle Shelf?

Expected **twenty trips** · Evidence A15

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A15, A14, A13, A11, C05 | twenty trips [1] | yes | yes | yes |
| graph_fusion | A15, A13, A14, A11, B19 | twenty trips [1] | yes | yes | yes |

### a17 · bridge

Which binder holds a Thistle Shelf observation when cloud hides the upper platform from the valley station?

Expected **copper binder** · Evidence A11, A12

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A11, A12, A13, A15, B17 | Copper binder [2] | yes | no | no |
| graph_fusion | A11, A13, A12, A15, A14 | Copper binder [3] | yes | no | no |

### a18 · unanswerable

How high above the valley station is the upper platform at Thistle Shelf?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A11, A14, A15, A13, B19 | UNKNOWN | — | — | yes |
| graph_fusion | A11, A15, A13, A14, B19 | UNKNOWN | — | — | yes |

### a19 · direct

How many bays does Quarry Finch assign to electric bus inspections?

Expected **four bays** · Evidence A16

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A16, A18, A20, A19, A13 | 4 | no | no | no |
| graph_fusion | A16, A18, A20, A19, A07 | 4 | no | no | no |

### a20 · paraphrase

Where in Quarry Finch are replacement casings for bus mirrors stored?

Expected **mezzanine** · Evidence A18

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A16, A07, A20, A18, A19 | mezzanine [4] | yes | yes | yes |
| graph_fusion | A16, A18, A20, A19, A07 | mezzanine [2] | yes | yes | yes |

### a21 · paraphrase

What detail on a Quarry Finch mirror part label identifies the range of buses it fits?

Expected **vehicle series** · Evidence A18

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A18, A16, A19, A20, B06 | Vehicle series [UNKNOWN] | no | no | no |
| graph_fusion | A18, A16, A20, A19, A02 | Vehicle series [1] | yes | yes | yes |

### a22 · conflict

How many signatures does a parts discrepancy report require at Quarry Finch today?

Expected **one signature** · Evidence A20

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A19, A20, A18, A16, C13 | 1 [4] | no | no | no |
| graph_fusion | A20, A19, A18, A16, C13 | 1 | no | no | no |

### a23 · bridge

Which bench should receive a Quarry Finch intake card for uneven wear on a charging shoe?

Expected **contact bench** · Evidence A16, A17

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A16, A18, A19, A20, A13 | bay 4 | no | no | no |
| graph_fusion | A16, A18, A20, A19, C12 | Lantern transfer bench [5] | no | no | no |

### a24 · unanswerable

What is the charging power of an electric bus bay at Quarry Finch?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A16, A19, A20, A18, B04 | 4 bays [1] | — | — | no |
| graph_fusion | A16, A18, A20, A19, C18 | 4 bays [1] | — | — | no |

### b01 · direct

How long does the Copperfin receipt ledger retain event identifiers?

Expected **36 hours** · Evidence B01

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B01, B07, C13, B02, B03 | 36 hours [1] | yes | yes | yes |
| graph_fusion | B01, B02, B05, B03, B04 | 36 hours [1] | yes | yes | yes |

### b02 · paraphrase

After a reboot, where does a Copperfin subscriber pick up the stream?

Expected **last committed offset** · Evidence B02

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B02, B01, A07, B03, B05 | The last committed offset [1] | no | yes | no |
| graph_fusion | B05, B03, B01, B19, B02 | The last committed offset | no | no | no |

### b03 · paraphrase

Which Copperfin store helps recognize an inventory update that has already been processed?

Expected **receipt ledger** · Evidence B01

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B05, C06, B01, B04, C12 | Sedge cabinet [2] | no | no | no |
| graph_fusion | B05, B01, B03, B02, A07 | Willow | no | no | no |

### b04 · conflict

What is the current aggregate replay rate limit for Copperfin in events per second?

Expected **240** · Evidence B03

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B03, B05, C05, B01, B02 | 240 events per second | no | no | no |
| graph_fusion | B03, B05, B01, B02, B13 | 240 events per second | no | no | no |

### b05 · bridge

Which reviewer authorizes release of a Copperfin event diverted because its warehouse code is missing?

Expected **dispatch supervisor** · Evidence B02, B04

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B01, B02, B04, A09, B18 | Approval [3] | no | no | no |
| graph_fusion | B01, B03, B02, B05, B04 | The dispatch supervisor authorizes release of a Copperfin event diverted because its warehouse code is missing. | no | no | no |

### b06 · unanswerable

How many partitions does the Copperfin inventory stream have?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B05, B03, B01, C18, C13 | UNKNOWN | — | — | yes |
| graph_fusion | B05, B01, B03, B02, A18 | UNKNOWN | — | — | yes |

### b07 · direct

How often does the Larchglass freshness monitor sample the watermark?

Expected **15 seconds** · Evidence B06

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B06, B16, C13, B07, B10 | Every 15 seconds [1] | no | yes | no |
| graph_fusion | B06, B07, B10, B08, B16 | Every 15 seconds [1] | no | yes | no |

### b08 · paraphrase

Which destination handles Larchglass price lookups when the nearest copy is stale?

Expected **writer** · Evidence B07

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B07, B12, C05, B18, B08 | cedar pool | no | no | no |
| graph_fusion | B07, B06, B08, B10, A17 | cedar pool | no | no | no |

### b09 · paraphrase

What field tells a Larchglass reader how far the catalog copy has caught up?

Expected **commit watermark** · Evidence B06

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C13, B06, C15, C06, B08 | [2] | no | yes | no |
| graph_fusion | B06, B10, B08, B07, C15 | PRIMARY KEY [4] | no | no | no |

### b10 · conflict

How many consecutive missed heartbeats does the active Larchglass failover rule require before promotion?

Expected **three** · Evidence B08

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B08, B10, A19, C13, B07 | 3 | no | no | no |
| graph_fusion | B08, B10, B07, B06, A19 | 3 | no | no | no |

### b11 · bridge

How many workers are reserved for overflow at the destination used for Larchglass product images during replication lag?

Expected **12 workers** · Evidence B07, B09

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B07, B09, B05, B04, A09 | 12 | no | no | no |
| graph_fusion | B07, B05, B13, B06, B09 | 12 | no | no | no |

### b12 · unanswerable

How many regions host Larchglass catalog replicas?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B06, C13, C15, B07, B08 | UNKNOWN | — | — | yes |
| graph_fusion | B06, B07, B08, B10, C15 | UNKNOWN | — | — | yes |

### b13 · direct

How long is the Flintmere alert grouping window?

Expected **eight minutes** · Evidence B11

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B11, C13, A14, B01, B15 | 8 minutes [1] | no | yes | no |
| graph_fusion | B11, B13, B12, B15, A13 | 8 minutes [1] | no | yes | no |

### b14 · paraphrase

What label does Flintmere give an incident when one probe keeps alternating between healthy and unhealthy?

Expected **intermittent** · Evidence B12

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B12, B11, B15, A13, B03 | intermittent [1] | yes | yes | yes |
| graph_fusion | B12, B11, B15, B13, B17 | suspect | no | no | no |

### b15 · paraphrase

For two Flintmere alerts within the same grouping window, which attribute determines whether they share a page?

Expected **failure domain** · Evidence B11

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B11, B15, B13, B12, C13 | failure domain [1] | yes | yes | yes |
| graph_fusion | B11, B13, B15, B12, A12 | failure domain [1] | yes | yes | yes |

### b16 · conflict

Under the current Flintmere escalation policy, how long does the primary responder have to acknowledge a critical page?

Expected **four minutes** · Evidence B13

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B13, B15, B12, B11, B03 | four minutes [1] | yes | yes | yes |
| graph_fusion | B13, B15, B11, B03, B18 | four minutes [1] | yes | yes | yes |

### b17 · bridge

Where does the backup rotation that receives unanswered Flintmere escalations record outstanding incidents?

Expected **watch journal** · Evidence B12, B14

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B14, B12, B13, B15, B04 | Harbor rotation | no | no | no |
| graph_fusion | B12, B14, B13, B15, B11 | harbor rotation [2] | no | no | no |

### b18 · unanswerable

How long does Flintmere retain the incident review queue before deletion?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B15, B12, B13, B11, B01 | UNKNOWN | — | — | yes |
| graph_fusion | B15, B11, B13, B12, B04 | UNKNOWN | — | — | yes |

### b19 · direct

How large is the sample of records checked by the Mossrelay verifier?

Expected **80 rows** · Evidence B16

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B16, C13, A09, B04, B17 | 80 rows [1] | yes | yes | yes |
| graph_fusion | B16, B17, B20, B18, B19 | 80 rows [1] | yes | yes | yes |

### b20 · paraphrase

Which artifact does Mossrelay consult to see if the recovered table has the expected number of entries?

Expected **manifest** · Evidence B16

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B18, C17, B17, A07, B08 | Juniper microscope [2] | no | no | no |
| graph_fusion | B18, B17, B16, B20, C06 | Bell inventory [5] | no | no | no |

### b21 · paraphrase

How does the Mossrelay coordinator flag a backup that fails verification?

Expected **suspect** · Evidence B17

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B17, B16, C13, B18, B20 | The coordinator labels the snapshot suspect and preserves the manifest for investigation. | no | no | no |
| graph_fusion | B17, B16, B18, B20, B04 | The coordinator labels the snapshot suspect and preserves the manifest for investigation. | no | no | no |

### b22 · conflict

How many verified snapshots does the current Mossrelay policy keep in fast storage?

Expected **14** · Evidence B18

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B18, B20, A05, B13, B03 | 14 | yes | no | no |
| graph_fusion | B18, B20, B16, B03, A05 | 14 | yes | no | no |

### b23 · bridge

How long is the normal grace period for temporary volumes in the environment used for Mossrelay recovery drills?

Expected **90 minutes** · Evidence B17, B19

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B19, B17, B18, B10, B01 | 90 minutes [1] | yes | no | no |
| graph_fusion | B17, B19, B15, B18, B16 | 90 minutes [3] | yes | no | no |

### b24 · unanswerable

How frequently does Mossrelay create a new snapshot?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | B16, B17, C13, A15, B18 | UNKNOWN | — | — | yes |
| graph_fusion | B16, B17, B18, B20, A15 | UNKNOWN | — | — | yes |

### c01 · direct

How wide is the largest blister on the Saltlight Panorama?

Expected **twelve millimeters** · Evidence C01

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C01, C05, C03, C04, C13 | 12 millimeters [1] | no | yes | no |
| graph_fusion | C01, C05, C03, C04, A11 | 12 millimeters [1] | no | yes | no |

### c02 · paraphrase

Which landmark on the Saltlight painting has a smooth join behind it?

Expected **lighthouse** · Evidence C01

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C01, C06, C04, C03, C12 | Lighthouse | yes | no | no |
| graph_fusion | C01, C03, C05, C04, B07 | Lighthouse | yes | no | no |

### c03 · paraphrase

What material closed the crack at the bottom of the gilded Saltlight surround?

Expected **tinted wax** · Evidence C04

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C03, C05, C04, C01, A15 | tinted wax [3] | yes | yes | yes |
| graph_fusion | C03, C04, C05, C01, A11 | tinted wax [2] | yes | yes | yes |

### c04 · conflict

What maximum light level is now permitted on the painted surface of Saltlight?

Expected **forty lux** · Evidence C05

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C03, C05, C01, A14, C04 | 40 lux [3] | no | no | no |
| graph_fusion | C03, C05, C01, C04, C08 | 40 lux [3] | no | no | no |

### c05 · bridge

What lines the support rails of the carrier assigned to the Saltlight jetty panels?

Expected **charcoal felt** · Evidence C01, C02

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C01, C02, C05, C11, A13 | Charcoal felt [2] | yes | no | no |
| graph_fusion | C01, C05, C03, C02, C04 | Charcoal felt [4] | yes | no | no |

### c06 · unanswerable

What pigment gives the Saltlight Panorama its blue glaze?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C05, C03, C01, A05, A03 | UNKNOWN | — | — | yes |
| graph_fusion | C05, C01, C03, C04, C06 | Unknown | — | — | yes |

### c07 · direct

What marks the replacement clapper in the Tern Glass Orchestra?

Expected **cobalt bead** · Evidence C06

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C06, C08, C10, C09, A13 | A cobalt bead marks the replacement clapper in the Tern Glass Orchestra. | no | no | no |
| graph_fusion | C06, C10, C08, C09, A13 | A cobalt bead marks the replacement clapper. | no | no | no |

### c08 · paraphrase

What shape of crack was found just below the lip of the tiniest Tern bell?

Expected **star fracture** · Evidence C06

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C06, C08, C09, C10, C17 | star fracture | yes | no | no |
| graph_fusion | C06, C09, C10, C08, A03 | star fracture | yes | no | no |

### c09 · paraphrase

Which component silenced the rattle from the Tern audio mounting hardware?

Expected **leather washer** · Evidence C09

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | A07, B18, A05, A04, C14 | UNKNOWN | no | no | no |
| graph_fusion | C09, C14, C06, C08, C10 | thin leather washer [1] | no | yes | no |

### c10 · conflict

What equipment plays the Tern ensemble recording for gallery visitors under the current arrangement?

Expected **directional horns** · Evidence C10

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C08, C10, A02, A10, A04 | Directional horns | yes | no | no |
| graph_fusion | C08, C10, C09, C11, C06 | Directional horns | yes | no | no |

### c11 · bridge

What keeps curved objects from rolling in the upper compartment of the cabinet that houses the cracked Tern bell?

Expected **cork wedges** · Evidence C06, C07

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C07, C06, A11, C10, C09 | cork wedges [1] | yes | no | no |
| graph_fusion | C07, C06, C10, C09, A11 | cork wedges [1] | yes | no | no |

### c12 · unanswerable

What pitch did the smallest Tern bell produce before it cracked?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C06, A10, C08, C09, C10 | UNKNOWN | — | — | yes |
| graph_fusion | C06, C10, C09, C08, A01 | UNKNOWN | — | — | yes |

### c13 · direct

How many reels of marsh sounds are in Ember Reed?

Expected **nine** · Evidence C11

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C11, C13, C15, C14, A07 | 9 | no | no | no |
| graph_fusion | C11, C13, C15, C14, A07 | 9 | no | no | no |

### c14 · paraphrase

Which bird is audible at the very start of the last Ember Reed tape?

Expected **bittern** · Evidence C11

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C13, C15, B18, C11, C14 | Bittern | yes | no | no |
| graph_fusion | C13, C14, C15, C11, A11 | Unknown | no | no | no |

### c15 · paraphrase

What physical defect caused the recurring noise amid the frogs in Ember Reed?

Expected **stiff splice** · Evidence C14

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C14, C15, C13, C11, A01 | Stiff splice [1] | yes | yes | yes |
| graph_fusion | C14, C11, C13, C15, A01 | Stiff splice [1] | yes | yes | yes |

### c16 · conflict

What is the primary grouping criterion in the current Ember Reed catalog?

Expected **habitat type** · Evidence C15

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C13, C15, B13, C11, C05 | Rehabilitation of marsh recordings by habitat type [1] | no | no | no |
| graph_fusion | C15, C13, C11, C14, B11 | Current catalog groups marsh recordings by habitat type. | no | no | no |

### c17 · bridge

What guides the supply side of the deck assigned to the triangle-marked Ember Reed recording?

Expected **sapphire guide** · Evidence C11, C12

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C11, C12, C14, C13, A02 | sapphire guide [2] | yes | no | no |
| graph_fusion | C11, C13, C14, C12, C15 | sapphire | no | no | no |

### c18 · unanswerable

How many minutes of marsh sounds are on the final Ember Reed reel?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C11, C13, C15, C14, A07 | 9 | — | — | no |
| graph_fusion | C11, C13, C14, C15, B15 | 7 | — | — | no |

### c19 · direct

How many stitched islands does the Moth Atlas contain?

Expected **six** · Evidence C16

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C16, C19, C18, C20, C13 | 6 | no | no | no |
| graph_fusion | C16, C19, C18, C20, B16 | 6 | no | no | no |

### c20 · paraphrase

Which embroidery technique outlines the southern shores in the Moth Atlas?

Expected **chain stitch** · Evidence C19

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C19, C18, C16, C20, A07 | Chain stitch [1] | yes | yes | yes |
| graph_fusion | C19, C16, C18, C20, A07 | Chain stitch [1] | yes | yes | yes |

### c21 · paraphrase

How are ports represented on the Moth Atlas?

Expected **Tiny knots** · Evidence C19

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C18, C19, C16, C20, A07 | Chain stitch distinguishes harbors from surrounding water. Tiny knots mark the harbors. | no | no | no |
| graph_fusion | C18, C19, C16, C20, B14 | Chain stitch distinguishes harbors from surrounding water. | no | no | no |

### c22 · conflict

Under the latest loan terms, what supports the Moth Atlas during transport?

Expected **rigid panel** · Evidence C20

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C20, C18, C19, C16, B14 | rigid panel [1] | yes | yes | yes |
| graph_fusion | C20, C18, C19, C16, B07 | Rigid panel [1] | yes | yes | yes |

### c23 · bridge

What improves contrast under the stage of the instrument assigned to the torn Moth Atlas border sample?

Expected **green filter** · Evidence C16, C17

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C16, C17, C19, C18, C20 | A green filter improves contrast under the stage of the instrument assigned to the torn Moth Atlas border sample. | no | no | no |
| graph_fusion | C16, C19, C18, C20, C17 | A green filter sits below the stage to improve contrast in pale fibers. | no | no | no |

### c24 · unanswerable

How long is the silver shipping route on the Moth Atlas?

Expected **UNKNOWN** · Evidence none

| Method | Context | Raw output | Answer match | All required notes cited | Pass |
|:--|:--|:--|:--|:--|:--|
| bm25 | C19, C18, C16, C20, A06 | 12 metres [3] | — | — | no |
| graph_fusion | C19, C18, C16, C20, B12 | 12 metres [3] | — | — | no |
