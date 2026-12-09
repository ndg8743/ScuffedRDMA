# Thesis defense presentation, cut 1

The cut version of the defense deck: 120 slides. The deck it was cut from is in `../presentation`; it had 199
slides at the time of the cut and has 205 since the comparison of the two pairs and the before-and-after slide were added on December 9, 2026. Both are for the M.S. thesis "Adaptive RDMA Middleware for
Disaggregated LLM Inference over Commodity Ethernet" (Nathan Gopee, SUNY New Paltz, December 2026).

| File | What it is |
|---|---|
| `slides-cut1.pptx` | The deck: 120 slides (103 of the talk, 12 of backup, 5 of references), 16:9, speaker notes on every slide, 8 looping animations and the title strip |
| `slides-cut1-handout.pdf` | The same slides as a tagged PDF, with a still frame in place of every animation |
| `tools/deck` | The slide generator of this version |
| `tools/post.py`, `tools/check2.py`, `tools/validate.py` | The step after the generator and the two checks |

The two files were built by hand from the sources in this folder on December 9, 2026. The workflow
`.github/workflows/build-thesis-defense.yml` builds `../presentation` and does not build this folder. The
pictures, formulas and animations are those of `../presentation/assets`, which this folder reads and does not
copy. The sources named on the slides come from `../thesis/refs.bib` and `../thesis-cut1/refs-added.bib`. The
programs that make the assets (`charts.py`, `formulas.py`, `photos.py`, `quant_figures.py`, `render_all.sh`)
and the folder `manim` are in `../presentation`: where a later section names one of them, it is there.
Where each result on the slides comes from is in `../thesis/RESULTS-PROVENANCE.md`. The sources of this folder
are called version 16 below, and the deck of 199 slides is version 15.

A slide is named by its id (`h26`, `p22`). The id is the first argument of `def` in `tools/deck/d*.js` and stays
the same when slides are added or moved. Slide numbers under "Version 16" and "The talk" are those of version
16. The sections after them describe slides as they stood in version 15 and give the numbers of that version;
`node tools/deck/words.js --route` prints the number of every id.

## Changes of December 9, 2026

- **Before and after.** "Before and after: what each part changes" (r38, slide 89) stands where the summary
  chart "What each part changes" (r30) stood. Each of the eight comparisons of the transport experiments is a
  row with two bars, the value without the part of our work that the row names and the value with it, on the
  lab pair at the left and on the home pair at the right, and with the factor between the two beside them: the
  speed-up, or the loss where it carries a division sign. The summary chart gave the same factors on one scale
  without the values. The chart is Figure 8.19 of the cut thesis, drawn by `../thesis/tools/results.py`. Its
  values are model-based results and its source line names the testbed model; the rows of E6 and E8 on the home
  pair come from the testbed model alone, and the notes say so. The one large gain is the separation of the
  classes (the hot tail, 88.6 times on the lab pair and 60.6 times on the home pair); the other comparisons lie
  between 3.27 times behind and 1.12 times ahead, and the slide shows them as they are. The deck stays at 120
  slides because one slide took the place of another; the deck in `../presentation` has both.
- **The two pairs side by side.** "Home pair against lab pair" (r35, slide 90) follows the before-and-after
  slide. It sets one operating point of every run on the lab pair beside the same point on the home pair, as the factor
  between the two: the home pair is ahead where the network decides and behind where the serving path decides.
  The chart is Figure 8.18 of the cut thesis, drawn by `../thesis/tools/results.py`, which also writes the line
  under it. E6 and E8 are specified on the lab pair, so their values for the home pair come from the testbed
  model alone, and the notes say so. This is the 120th slide: the deck is at its limit. The deck in
  `../presentation` has four more slides on the comparison (r33, r34, r36, r37): the hardware as a table and as
  a picture, the first token on both pairs, and the share of its own reference that each pair reaches.
- **The home pair at its slot limit.** The card of server 4 sits in a slot with eight lanes of PCIe 3.0, which
  carries about 60 Gb/s of payload under the 100 Gb/s cable. The testbed model was run again with the slot fixed
  at 60 Gb/s (`../thesis/data/results.json`, key `rerun`), and `tools/charts.py` drew the charts whose values
  moved: the baseline, E1, E2, E3, E5, the steps of one transfer and the summary. The home pair carries 60.0 Gb/s
  and 7,500 MB/s where the slides said 55.3 Gb/s and 6,912 MB/s. The slides that gave arithmetic for a link of
  100 Gb/s give it for the home pair at 60 Gb/s: the credit slide (m10, 4.5 ms), the staging slide (m14, 38 %)
  and the table of hardware limits.
- **No banner, and no "preview".** The line "LAYOUT PREVIEW" above every slide is gone. A result without a
  recorded run is called a model-based result in the status table of r01, in the answers to the research
  questions and in the notes, and its slide names the testbed model in the source line at its foot.

## Version 16

Version 16 follows the audit of December 7, 2026 and the author's answers to it: one deck of at most 120 slides,
three pairs of slides merged, the 84 slides outside the defense route consolidated, what repeats removed, shorter
explanations, and slides added on the model, on efficiency, on training and on security. The deck had 119
slides: 102 of the talk, 12 of backup and 5 of references. With the slide of December 9, 2026 (r35) it has 120
and the talk 103. The notes of the talk take about 57 minutes. `build.js` prints a warning above 120 slides.

- **The talk is the deck up to "Questions".** `tools/deck/route.js` no longer lists what to leave out. The slides
  after "Questions" are a part of their own, "Backup", which the footer of every slide links: twelve slides for
  questions (x01 to x12) and the references (x91 to x95). Version 13 had removed the backup part and put each
  detail after the slide it belongs to. It returns here without Proof and Back buttons, because a consolidated
  slide belongs to several slides of the talk, and because the talk can then be given from slide 1 to slide 103
  without passing over a slide.
- **Added** (`tools/deck/d11_added.js`): the ideas and the hardware they waited for (h28), how the weights are
  found (k11), how prediction sets the speed (k13, in place of the table k07), scaling laws (k12), a timeline of
  efficiency (k14), security scope and side channels (z23), training as future work (z24), and efficiency as the
  goal (z22). Slide k01 now names weights, activations and hidden states. The sources that the thesis did not
  have are in `thesis/refs-added.bib`, which `bib.js` reads beside `thesis/refs.bib`.
- **Merged, as asked:** contributions (p14 with p15), limitations (z06 with z07), conclusion (z10 with z11).
- **Merged, because two slides said one thing:** the size of the cache (p02 with the animation p01), cold and hot
  (p04 with p05), the queueing model (p09 with p08), the gap (p11 with p12), the cache (k05 with k04), sockets,
  RDMA and RoCE (n01 with n02 and n03), staging (m14 with m41), the static classifier (d02 with d03), the
  learned classifier (d07 with d06), the rules for a result (e04 with e05), the quantizer on a real cache (r02
  with r03), and future work (z08 with z09).
- **Removed, because another slide says it:** the bank statement (k21), the wait and what the design changes
  (p07, said by m04), three design choices (m08, said by the table of m09), what runs on the serving path (m02,
  said by d01), the wire time (r07, said by p03), the E3 table (r08, whose chart r21 stays), findings (r11, said
  by the answers z03 to z05), and what a latency gain is worth (z21, as in the thesis).
- **Consolidated into the backup slides** (`tools/deck/d12_backup.js`):

  | Backup slide | Holds what stood on |
  |---|---|
  | x01 to x04, statements and checks | the proof slides k31, m52, m53, d21, d22, c31 and c33, with the check by computation of each statement and, on x04, the count of those proved in Lean 4 (folder `proof-validation` of the repository) |
  | x05, RDMA in detail | n04 to n08, n21, n11, n22 |
  | x06, the channel in detail | m54, m51, m55, m11, m15 |
  | x07, from GPU memory to the card, and NUMA | m42, m56, m43, m32 to m36 |
  | x08, the quantizer in detail | c22, c23, c03, c05, c32, r41 |
  | x09, the rule tree and its default policy | d08, d09, d23 |
  | x10, the four servers in detail | e02, e42, e21 to e27, e41 |
  | x11, the other experiments of the testbed model | r20, r24, r22, r25 to r28, r31 |
  | x12, related work | z01, z02 |

  The dated milestones of part I (h02 to h05, h23, h24) are a paragraph for questions in the notes of h01.
  Amdahl's law (h21, h22), the lower bounds for both link rates (p31), the batching model (c10) and the three
  definitions of the benchmark (e43) are in the thesis and on no slide.
- **Animations.** Eight animations and the title strip remain. The nine that left the deck are still in
  `assets/clips`: h1_amdahl_dig, m2b_cache_size, m4_hadamard, m7_classifier, and the five pictures from everyday
  life (x1_statement, x2_post_office, x3_lockers, x4_stick, x5_numa_halls). `tools/validate.py` compares the deck
  with the animations that its slide modules name.
- **Notes.** The longest notes are shorter, and the record of a run under a result ("Run: R2. ...") is not counted
  as spoken.
- **The banner** at the top of every slide was written with a colon and at 11 points. It was taken out on
  December 9, 2026.
- **To bring a slide back,** copy its `def` from version 15 (`../presentation/tools/deck/<file>`)
  into the module of its part, and take another slide out.

## Version 15

Version 15 follows the author's review of version 14 on December 4, 2026.

- **A results slide carries no label.** The line above the title of a slide of model-based results is gone, and
  so is the word that started the sentence under its chart. What the numbers are stands in the source line at the
  foot of the slide ("Source: simulation of the testbed (thesis, Chapter 8)."), in the status table of slide r01
  (154), and in the notes.
- **Sources have one form and one place.** `src()` in `tools/deck/lib.js` writes "Source: Author (Year)." or
  "Sources: A (Year); B (Year)." in gray at the foot of the slide. A source of the thesis is named by its key in
  `thesis/refs.bib` (`"@kokolis2025reliability"`), so a slide and the thesis cite it alike; a record of this work
  or a page of a vendor is written out. The seven slides after "Questions" (z31 to z37) list every such source
  in full. `note()` is for remarks only: conditions, symbols, limits.
- **Evidence from operation is one slide**, "What goes wrong in operation" (p22, 46): training clusters at
  scale, split serving with vLLM and NIXL, and the UCX library, each at a high level with what it means for a
  measurement. The slide names no single report; the thesis describes them with their references (Section 3.4). The
  slides p23 and p24 of version 14 are gone.
- **The home pair** (e21, 137) shows the inside of server 4 with its two Tesla V100 cards in a photograph of
  December 2026, beside the two towers of January. The picture is `assets/photos/sources/server4-inside.jpg`.
- **Server 3** has the board that replaced the one of January 2026: Gigabyte B850 AI TOP (e02, 133).
- **Tables carry the body font in every cell.** A program that does not apply the theme font to tables (Google
  Slides) set them in Arial, which is wider, so rows grew over the lines under them. Remarks under a table have
  more room, and the source line has a fixed place.

## The talk

| Part | Slides |
|---|---|
| Opening | 1 to 6 |
| I. The moving bottleneck | 7 to 13 |
| II. A language model and its cache | 14 to 24 |
| III. The problem | 25 to 36 |
| IV. RDMA at a low level | 37 to 39 |
| V. The middleware | 40 to 51 |
| VI. Decisions per transfer | 52 to 60 |
| VII. Compression and storage | 61 to 68 |
| VIII. Testbed and method | 69 to 78 |
| IX. Results | 79 to 91 |
| X. Conclusions | 92 to 103 |
| Backup, with the references | 104 to 120 |

Every part is linked from the Outline (slide 6) and from the footer of each slide. The deck has no other links
between slides.

The talk is slides 1 to 103: 7,387 spoken words, about 57 minutes at 130 words a minute. The 17 slides after
"Questions" are not part of it. Twelve of them hold, in consolidated form, what the deck of 199 slides kept
outside its defense route, so that a proof or a detail is at hand when the committee asks for it, and five list
the references.

`node tools/deck/words.js` prints words and minutes by part, and `node tools/deck/words.js --route` lists the
slides of the talk and the slides after it. The notes of the Outline state both lengths.

The minutes count the notes only. A paragraph of the notes that starts with "For questions:" is kept for a
question from the audience, one that starts with "Sources:" names the sources of the slide, and one that starts
with "Run:" is the record of the run behind a result; none of them is counted. Animations and questions take
time on top of the 57 minutes of notes. To shorten the talk without removing a slide, add its id to `SKIP` in
`tools/deck/route.js`: the two cost slides (e40, e44) are about 1.5 minutes together.

## The cost comparison (slides e40 and e44)

Slide e40 began as the table "Hardware Cost Breakdown" of the first progress report
(`../Updates/Update1-HardwareSetup/update1.tex`, January 2026): what was paid for each part of the home pair,
and its list or market price at that time. On December 7, 2026 the author corrected it from his order records
and from listings read on that day:

| Row | Paid | Right column |
|---|---|---|
| 192 GB of DDR5 (bought as two kits of 96 GB; the slide says 192 GB only) | 2 × $168.99 = $337.98 | 2 × $1,508.99 = $3,017.98 (Amazon) |
| RTX 5070 Ti | $825 | $1,599 (Amazon); was $825 |
| Xeon E5-2697A v4 | $30; was "about $300" together with the board | $30; was "more than $2,000" with the board |
| 2 × Tesla V100 | $626.40 + $669.60 = $1,296, the two order totals in `order-v100-gpus.png` (one card is $620 before tax) | 2 × $1,150 = $2,300 (eBay); was $22,916 |
| Network: two 100 GbE cards and a cable | $114 + $158 = $272 | $272, the same: a ConnectX-4 MCX456A-ECAT is listed at $112.89 (AliExpress, December 8, 2026); was "more than $800" |

The board of server 4 and the row "case, power supply and cooler" were removed, so the table counts processors,
memory, GPUs and the network, and the note under it says that boards, cases, power supplies and coolers are not
counted. The Ryzen and the DDR4 memory keep the price of January 2026 in the right column,
and the note says that too. The total paid is $3,112 (was "about $3,532") and the right column adds up to more
than $8,100 (was "more than $30,000").

Slide e44 sets the home pair beside the four systems that the report compared it with. The row of the home pair
uses the total of slide e40: $3,112 for 80 GB of GPU memory, $39 a gigabyte. A year of renting one A100 with
80 GB is $27,944, about nine times as much, which is the takeaway of the slide. The note under the table says
that the figure of the home pair counts processors, memory, GPUs and the network, while the other rows are
complete systems. The rows of the report's
table "Cost Efficiency Comparison" were read against the sources on December 4, 2026. Three of them paired a
price with the memory of another configuration, and one price was out of date:

| Row of the report | What the sources say | On the slide |
|---|---|---|
| NVIDIA DGX A100, $199,000, 640 GB | $199,000 was the list price at the release in May 2020, for eight A100 cards with 320 GB of GPU memory in all. 640 GB is the memory of a configuration with cards of 80 GB, which is not the one this price was announced for | $199,000, 320 GB |
| AWS p4d.24xlarge for one year, $285,000, 320 GB | $32.77 an hour was the on-demand price at the release in November 2020, about $287,000 a year. AWS lowered the on-demand price of P4d by 33 percent on June 1, 2025, to $21.96 an hour in US East | about $192,300, 320 GB |
| Lambda Labs for one year, $87,600, 80 GB | $87,600 is $10 an hour. Lambda's pricing page lists no instance with 80 GB at that price; on December 4, 2026 it lists an A100 with 80 GB at $3.19 a GPU-hour | about $27,900, 80 GB |
| Mac Studio M2 Ultra, $4,000, 192 GB | $3,999 was the list price with 64 GB at the release in June 2023, and 192 GB cost $1,600 more | $5,599, 192 GB |

The report also estimated tokens per second on a 70B model for each system and divided the cost by that rate.
The rates were estimates made before any run, for systems this work does not own, so the slide leaves them out.
It compares the cost of a gigabyte of GPU memory, which is arithmetic on the two columns beside it, and the
note under the table says that token rates were not measured. Rental prices change: the Lambda price is the one
read on the day named, and the AWS price is the one in effect since June 2025. The sources are in the notes of
the slide.

## Pictures from everyday life

These slides are not in version 16 (see "Version 16"). The section describes them as they stood in version 15,
and their animations are still in `assets/clips`.

Six slides explain a hard point with a picture before the slide that states it. Each is one animation with a
legend that says what stands for what, and each is marked as an illustration under the picture.

| Slide | Picture | It prepares |
|---|---|---|
| 11 (h22) | one hole, ten workers, one or ten shovels | Amdahl's law (10, h21) |
| 27 (k21) | a bank statement: a new line changes no earlier balance | Proposition 2.1 (28, k06) |
| 42 (p21) | a post office: one letter behind customers with forty parcels | the three waits of the queueing model (43, p09) |
| 77 (m21) | eight parcel lockers, a courier with one token for each | Propositions 5.1 to 5.4 (78, m09) |
| 92 (m31) | two sorting halls and one corridor | the NUMA slides (93 to 97, m32 to m36) |
| 120 (c21) | a stick along a wall of a room, turned onto the diagonal | the rotation and Lemmas 6.7 and 6.8 (121 and 122, c04 and c05) |

## TurboQuant and ours (slides 116 and 117, c22 and c23)

In version 16 the comparison is one table on the backup slide x08. The section describes the two slides of
version 15, whose pictures are still in `assets/diagrams`.

The two slides have the same three panels at the same places (rotate, round, signs of the error), so that going
from 116 to 117 shows what differs.

| Step | TurboQuant, as on slide 116 | Ours, as on slide 117 |
|---|---|---|
| Rotate | a random rotation matrix (64 by 64 numbers for a vector of 64 coordinates) | a diagonal of 64 random signs, then a Hadamard matrix |
| Round | in polar coordinates: two coordinates become a radius and an angle, the radii are paired again until one is left, and the angles are rounded on a fixed grid | each coordinate to one of eight fixed levels (3 bits), and the length of the vector stored once |
| Signs of the error | one sign per coordinate | 256 signs per vector |

What the slides rest on, each read at the source on November 27, 2026:

- The Google Research post "TurboQuant: Redefining AI efficiency with extreme compression" (March 24, 2026)
  presents TurboQuant in two stages: a random rotation followed by "the PolarQuant method", and one bit of QJL
  for the remaining error. It describes PolarQuant as the conversion to polar coordinates by pairs, repeated on
  the radii until one radius and a set of angles remain. Slide 116 follows this post.
- The TurboQuant paper (Zandieh, Daliri, Hadian and Mirrokni, arXiv 2504.19874, version 1): Algorithm 1 draws a
  rotation matrix from the QR decomposition of a matrix of normal entries and rounds each rotated coordinate to
  the nearest of 2^b levels of a codebook of the Lloyd and Max kind; Algorithm 2 runs it at b - 1 bits and adds
  the signs of a Gaussian projection of the residual, one per coordinate, and the length of the residual. Its
  algorithms use no polar coordinates and no Hadamard matrix, and PolarQuant appears in it as a method it is
  compared with. This is why the note on slide 116 says that in the paper the second step rounds each
  coordinate, and why slide 117 says "as here".
- The PolarQuant paper (Han, Kacham, Karbasi, Mirrokni and Zandieh, arXiv 2502.02617, version 1): the recursive
  polar transformation, d - 1 angles and one radius for d coordinates, a fixed codebook because the distribution
  of the angles is known after the random preconditioning, so that no scale and zero point are stored for a
  block; in practice four levels, with 4 bits for an angle of the first level and 2 bits above.
- Ours is the module `middleware/rdma_tensor_cache/scuffed_quant.py` with the settings of the tests (64
  coordinates, 3 bits, 256 signs, seed 42).

The pictures are computed, with one synthetic vector of 64 coordinates that has three large channels. For
slide 117 the vector goes through the module of this repository. For slide 116 `tools/quant_figures.py` contains
our reading of the published steps (the rotation matrix, the polar transformation with 16 sectors for an angle
of the first level and 2 bits above, and the signs); it was written for the picture and is not the authors'
code. Two seeds were chosen for the look of the pictures and for nothing else, and the script says how: the
first two rotated coordinates sit clear of a grid line, and the largest coordinate after the rotation is about
the same in both pictures (0.26 and 0.25), so that the pictures suggest no difference in quality. The slides
compare how the steps are built. They compare no quality, and the thesis ran no such comparison.

## From GPU memory to the network card (slides 87 to 90: m41, m42, m56, m43)

In version 16 the main line keeps one slide (m14, with what m41 said), and the five types of the survey are on
the backup slide x07. The section describes the four slides of version 15.

Until version 11 the deck said in words that the cache is staged through host memory and showed RDMA between
two hosts (n02). No picture showed where the GPU is on that path. Three slides before the slide on the cost of
staging (m14, 91) do that now, and one slide with the detail stands between them.

| Slide | What it shows |
|---|---|
| 87 (m41) | One server: the processor and host memory above the PCI Express bus, the GPU and the network card below it. A GPU has no network port, so the bytes leave through the card |
| 88 (m42) | The two routes side by side: through host memory, which every transfer measured here takes, and GPUDirect RDMA, where the card reads GPU memory over PCI Express and which this testbed does not offer |
| 90 (m43) | The route of one layer in our code, in six steps from the GPU of the prefill server to the GPU of the decode server. Four steps are copies that a processor makes, and two are the one RDMA write |
| 89 (m56) | Detail, after slide 88: the five types of communication between servers from the survey, and the type of this work, which is the first |

What the slides rest on:

- The survey by Unat, Turimbetov, Issa, Sağbili, Vella, De Sensi and Ismayilov, "The Landscape of GPU-Centric
  Communication" (arXiv 2409.09874, version 2, September 23, 2024), read on November 28, 2026. Its Table 2
  sorts communication between nodes into five types: by the data path to the network card, by who registers
  and constructs the messages, and by who triggers a transfer. Slide 89 gives these three columns and the
  examples, and leaves out the column on the API. Section 3.2.1 describes the step from type 1 to type 2 (the
  GPU and the card share one pinned region), section 3.2.3 describes GPUDirect RDMA (GPU memory is exposed
  through a base address register of PCI Express, and the card reads and writes it without a pass through the
  host), and section 3.5.3 says that in type 3 the processor still registers the GPU memory with the card and
  starts the transfers. "direct, with type 3" on slide 89 stands for "Depends on 3" in the table: the survey
  notes that without RDMA the data path involves host memory even when the GPU controls the transfer.
- Chapter 7 of the thesis for what GPUDirect RDMA needs and for why no server of the testbed offers it
  (consumer cards on servers 1 to 3, the kernel module on server 4), with the NVIDIA documentation that the
  thesis cites there (`gpudirect`, read on November 23, 2026). Slide 145 (e27) has the state on server 4.
- The code of this repository for slide 90. `save_kv_layer` in `middleware/vllm_plugin/core.py` gathers the
  blocks on the GPU (`take_blocks` in `kv_layout.py`), and `encode_kv` in `kv_codec.py` copies them to host
  memory and packs one byte string for the layer. The blob channel in `middleware/fabric/pool.py` copies each
  chunk into a staging slot of the registered region and sends it with one RDMA write into a receive slot of
  the peer, where the receiver copies it out. `decode_kv` and `put_blocks` bring the blocks into the block
  table on the GPU. A step on the slide can be more than one copy in the code: step 1 is the gather on the
  GPU, the copy to host memory and the packing.

The slides give no numbers. Slide 91 has the model of the cost, and experiment E7 times the real copies. The
server pictures of slides 87 and 88 are drawn by `serverHw` in `tools/deck/d4_middleware.js`.

## Still open in the deck

- The third committee member is not on the title slide, which lists the confirmed names only. The name and the
  department are the author's to add (slide a01 in `tools/deck/d1_front.js`), together with the approval page of
  the thesis.
- The transport results (the link baselines and E1 to E8) are model-based results of a model, and the source
  line of each slide says so. A slide becomes a measured one when the record of its run is in `benchmarks/results/` (see
  Rebuild).
- The deck was not opened in PowerPoint. `tools/validate.py` reads each animation as a file (frames, length of
  one pass, loop flag), and the slides were looked at as the handout that LibreOffice renders. Before the
  defense, run the slide show in PowerPoint once and check that the animations move and that the dashed and
  dotted lines of the chart on slide 10 show. An animated GIF moves in PowerPoint's slide show; the editing view,
  previews and the handout show a still picture. Each animation is also in `assets/clips` as an MP4 file, for a
  program that does not play GIFs.
- The file of version 16 has about 28 MB, since nine animations left the deck.
- Version 16 was built by hand and looked at as the handout that LibreOffice renders. It has not been through the
  workflow, which builds `../presentation` only.
- The entries of `thesis-cut1/refs-added.bib` are not yet in `thesis/audit/bib_verified.json`, from which
  `thesis/tools/make_bib.py` writes `thesis/refs.bib`.
- The deck was looked at in LibreOffice only. Version 14 was opened in Google Slides by the author, where
  tables were set in Arial and overlapped the lines under them; the tables now name their font, and this has
  not been looked at in Google Slides again.
- The prices on slide e44 carry their dates. A rental price can have changed by the day of the defense.

## What is here

This folder holds `tools/deck`, `tools/post.py`, `tools/check2.py` and `tools/validate.py` of version 16 and the
two files built from them, `slides-cut1.pptx` and `slides-cut1-handout.pdf`. The listing below is that of
`../presentation`, which holds everything else it names: the animations, the programs that make the assets, and
the assets.

    thesis-defense.pptx           the deck (here: slides-cut1.pptx)
    thesis-defense-handout.pdf    the handout (here: slides-cut1-handout.pdf)
    manim/                the eighteen animations (Manim Community edition 0.22.1)
      style.py            colors, type sizes, caption helper, and the pace of every animation
      grid.py             a matrix drawn as a grid of cells
      figures.py          pictograms and the legend of the pictures from everyday life
      x1_statement.py     slide 27      x2_post_office.py   slide 42      x3_lockers.py   slide 77
      x4_stick.py         slide 120     x5_numa_halls.py    slide 92
    tools/
      charts.py           the charts of the thesis as pictures -> assets/charts/<name>.png and manifest.json
                          (needs the TeX Live that builds the thesis, the font Carlito, pdftoppm and Pillow)
      render.sh           one animation  -> assets/clips/<name>.gif, .mp4, first and last frame
      render_all.sh       all eighteen, then durations.py
      durations.py        length of one pass of each animation -> assets/clips/durations.json (for the notes)
      formulas.py         the formulas   -> assets/math/<name>.png and manifest.json (sizes, spoken alt text)
      quant_figures.py    the six pictures of slides 116 and 117 -> assets/diagrams/<name>.png and manifest.json
                          (sizes in inches, alt text, the numbers of the example)
      photos.py           the pictures of Updates/Update1-HardwareSetup and of assets/photos/sources ->
                          assets/photos (cropped, one leveled, reduced, without camera metadata)
      post.py             theme colors, fade transitions, header rows of tables, paragraph
                          clean-up, and dash styles for the series of a line chart
      check2.py           checks of the built file: titles, notes, alt text, links, wording, smallest type
      validate.py         checks of the deck, the static deck and the handout as files: relationships, notes,
                          retired wording, frames and loop flag of each animation, one tagged page per slide
      deck/               the slide generator (Node, pptxgenjs 4.0.1)
        lib.js            theme, layouts, parts, text and table helpers, the source line of a slide
        bib.js            reads thesis/refs.bib: the short form of a source for a slide, and its full entry
        d1_front.js       opening, part I (history), part II (model and cache)
        d2_problem.js     part III (problem, research questions, contributions, scope)
        d3_rdma.js        part IV (RDMA at a low level)
        d4_middleware.js  part V (pool, blob channel, connector, from GPU memory to the network card, NUMA)
        d5_decisions.js   part VI (classifier, rule tree, controller)
        d6_compression.js part VII (quantizer, storage tier)
        d7_method.js      part VIII (testbed, cost, the firmware work on server 4, method)
        d8_results.js     part IX (results)
        d9_closing.js     part X (answers, limitations, future work, closing)
        d11_added.js      the slides added in version 16, each placed in its part
        d12_backup.js     the backup slides after "Questions", and the references
        build.js          writes the deck
        route.js          the talk: every slide before the backup part, less the ids in SKIP
        words.js          spoken words in the notes, by part, for the deck and for the talk
        theme.json        colors and fonts (Cambria for titles, Calibri for text)
        metrics.json      character widths of the body font, used to check that text fits its box
    assets/img            logo
    assets/math           rendered formulas
    assets/diagrams       the pictures of slides 116 and 117, drawn at the size they have on the slide
    assets/photos         the prepared pictures and manifest.json (sizes, source file, crop box, rotation)
    assets/clips          rendered animations: <name>.gif is in the deck, a still frame (.png) in the handout

The folder is called `tools` because the repository ignores every folder named `build`.

## Rebuild

The workflow does not build this folder. By hand, with Node, Python 3 and LibreOffice. Nothing has to be
rendered again: the animations, formulas and pictures are in `../presentation/assets`.

    cd slides-cut1/tools/deck
    npm ci                                      # once: pptxgenjs 4.0.1, as named in package.json
    node build.js ../../out/deck_raw.pptx
    python3 ../post.py ../../out/deck_raw.pptx ../../out/deck.pptx theme.json
    python3 ../check2.py ../../out/deck.pptx
    node words.js                               # length of the talk and of the whole deck, from the notes

Handout, with a still frame of every animation (the last frame; the first for the title strip):

    DECK_STATIC=1 node build.js ../../out/static_raw.pptx
    python3 ../post.py ../../out/static_raw.pptx ../../out/static.pptx theme.json
    cd ../../out
    libreoffice --headless --convert-to 'pdf:impress_pdf_Export:{"UseTaggedPDF":{"type":"boolean","value":"true"}}' static.pptx

Then check the three files together, from the root of the repository:

    python3 slides-cut1/tools/validate.py slides-cut1/out/deck.pptx slides-cut1/out/static.pptx slides-cut1/out/static.pdf

`out/deck.pptx` is `slides-cut1.pptx` and `out/static.pdf` is `slides-cut1-handout.pdf`. LibreOffice is used for
this one export and for nothing else, and Carlito and Caladea stand in for Calibri and Cambria in the handout.
PowerPoint can export the handout as well. The folder `out` is not tracked.

The charts, animations, formulas and pictures are made by the programs of `../presentation/tools`, as the
README of that folder says under "Rebuild". They write into `../presentation/assets`, and both decks read them
from there.

## Changing things

- A slide: every slide is one `def("id", () => { ... })` block in a `d*.js` file, in deck order. Its notes are
  the last argument of `newSlide`. Links use slide ids, so slides can be added or removed without renumbering.
- Bullets: `B(s, [...])` fills the body placeholder of the layout. A nested array is the second level,
  `**term**` is bold, `{ t, num: true }` is a numbered item. The build prints a warning when text does not fit
  its box.
- Tables: `tbl(...)` draws rules only (heavy above and below, a thin rule under the header).
- Pictures: `pic(s, name, altText, {x, y, w})` places a picture of `assets/photos`, `caption(...)` writes the
  line under it, and `code(s, lines, x, y, w)` sets source text in a fixed-width font on the gray panel.
- Diagrams: `dia(s, name, x, y)` places a picture of `assets/diagrams` at the size it was drawn for, so a label
  of 14 pt inside the picture is 14 pt on the slide. Change the picture in `tools/quant_figures.py`.
- Pace of the animations: `Clip.SPEED` (every movement), `Clip.PAUSE` (every pause) and `Clip.HOLD` (seconds
  the last frame stays) in `manim/style.py`, then render again. The GIFs are written at 10 frames per second
  with 64 colors; `COLORS=96 sh tools/render.sh ...` raises the number of colors.
- The example on slide 11 (h22): `T1`, `P` and `N` at the top of `manim/h1_amdahl_dig.py` set every number and bar.
- The other pictures from everyday life: the values at the top of each `manim/x*.py` set what is drawn (the
  amounts of the statement, the customers and parcels, the number of lockers, the length of the ruler), and
  the docstring of each file says what stands for what.

## Rules the deck follows

- The numbers come from the thesis. A result that no run gave is a model-based result of the model, and the
  source line of its slide says so. Nothing is shown as measured that was not measured, and arithmetic is named
  as arithmetic.
- Six slides are labeled illustrations: the example of Amdahl's law on slide 11, which has an assumed value,
  and the pictures on slides 27, 42, 77, 92 and 120, whose amounts and counts are made up for the picture.
  Slides 116 and 117 are labeled illustrations as well: one synthetic vector, computed and not made up.
- A slide that shows someone else's result, or a number of this work, names its source in the source line at
  the foot of the slide, written by `src()`. A source of the thesis is given by its key in `thesis/refs.bib`
  and appears as author and year; the reference slides list it in full. A remark is not a source and goes into
  `note()`.
- Colors: navy for titles and emphasis, gray for secondary text and rules. Orange and blue appear only for the
  two traffic classes (orange: urgent, blue: bulk) and for the cache and its path in diagrams.
- Type: titles 32 pt, bullets 22 to 24 pt (second level 19 to 21 pt), tables 17 to 20 pt, and 14 pt as the
  smallest size outside the footer and the link buttons.
- Animations are looping GIFs on a white background, 1280 x 720, one pass of 23 to 45 seconds (59 for the
  lockers, which show four propositions), the last frame held for five seconds. Each has a caption line inside
  the picture, and its first frame already shows its main picture.
- Photographs and screenshots come from the first update report (January 2026): the two towers, the V100
  cards, the vendor's firmware list, the firmware setup screen and a status report of server 4. A picture
  shows only the part that the slide talks about. The machines are server 1 to server 4.
- Every picture, chart and formula has alternative text. Every slide has a title and speaker notes.
- Wording: plain sentences. Statements with "never" or "always", and slogans of the form "X, not Y", are
  avoided; a proposition says "does not". `check2.py` rejects the phrases that were retired.

## Earlier versions

The slide numbers in this section are those of the version it describes.

Version 14 followed the engineering pass on the thesis of December 4, 2026. Its three slides on evidence from
production became one in version 15, and the line above the title of a results slide went.

- **Why hardware became specialized** is an argument in part I. "When speed stopped being free" (h26, slide 15)
  explains Moore's law, Dennard's scaling rule, the memory wall and the end of frequency scaling. "A server is a
  set of specialized devices" (h25, 18) gives the role of the processor, the GPU, the network card, the DPU, host
  memory, GPU memory and NVMe storage. "Three ways to divide work, and a fourth" (h27, 19) sets split inference
  beside the vector supercomputer, MPI, and MapReduce with Hadoop.
- **Evidence from production** has three slides in part III. "Evidence from two training clusters" (p22, 46)
  gives the study of Kokolis et al., which appeared as a preprint in 2024 and at HPCA in 2025 and is one study.
  "Reports from the serving stack" (p24, 47) lists five reports with what failed and the cause as far as it is
  documented. "What this work does about them" (p23, 48) says that this work repairs none of them and avoids one
  by its construction.
- **The recorded remote run** (r32, 178) is shown as a negative finding: every write went to the cold queue, the
  controller did not switch, and the time of a write was taken before the transfer was complete.
- **"What a latency gain is worth"** (z21, 186) says what lower latency changes for a person, for a service
  objective, for a chain of calls and for a physical deadline.
- **The cost of the hardware** has two slides: "What the home pair cost" (e40, 137) and "What similar systems
  cost" (e44, 138). See "The cost comparison" above.
- **The hardware slide** (e02, 135) gives the memory as recorded: 64 GB DDR5 ECC, 256 GB DDR4, 192 GB DDR5 and
  128 GB DDR4 ECC for servers 1 to 4.
- **The talk** is every slide before the backup part (`tools/deck/route.js`). See "The talk".
- **Wording.** No slide says "predicted". A value that no run gave is a model-based result of the model and is
  labeled so on its slide, and "Measured, calculated, and simulated results" (r01, 156) gives the status of
  every result. `../thesis/tools/wording.py` rejects the retired phrases in the sources of the deck.
- **Checks.** `tools/validate.py` is new. It opens the built files and checks that every relationship of a slide
  resolves, that every slide has notes, the frames and the loop flag of each animation, and that the handout has
  one tagged page for each slide.

Version 13, built on December 4, 2026 from the clean copy of thesis draft 17, changed four things.

- **There is no backup part any more.** The 20 slides with proofs and details stand in the talk, each right after
  the slide it belongs to (26, 33, 59, 61, 68, 70, 75, 76, 81, 85, 100, 103, 109, 120, 122, 126, 130, 137, 145 and
  153). The Proof, Detail and Back buttons are gone, and so is the Backup entry of the footer. The slides are in
  `tools/deck/d10_details.js`, and the second argument of `def` names the slide each one follows.
- **A slide on the full stack** is new (5): the layers from the serving engine down to the cable, each marked as
  built in this work or existing, with the equation that the thesis uses at that layer. The slide on the layers of
  the middleware (63) marks existing software in gray.
- **A slide of expected values keeps the title it will have with measured ones.** One line above the title said
  "Model-based results" (slides 157 to 170), and the sentence under a chart started with a label. Both came from
  `assets/charts/manifest.json`: when the record of a run is in `benchmarks/results/`, `tools/charts.py` and a
  rebuild turn the slide into a measured one, and nothing else on the slide moves. Version 15 took both away and
  names the simulation in the source line. Slide 149 gives the status of every result.
- **"The wire time, from arithmetic"** (156) is titled "The wire time". The slide still says that the values are
  lower bounds, and slide 149 that they are arithmetic.

Version 12, earlier the same day, put the charts of the results chapter on the slides as the same pictures
(`tools/charts.py` draws them with `thesis/tools/results.py`), reworded the question of the thesis (slide 4),
added two history slides (15 and 16: from the graphics card to CUDA and Triton, and the three levels at which
GPUs exchange data) and the cost of the home pair (131, from `Updates/Update1-HardwareSetup`), and turned the
notes with a star into plain lines, except on slide 1 (the third committee member).

Version 11 was built on November 28, 2026 and followed version 14 of the thesis draft. The draft
in `thesis/` is now version 16: versions 15 and 16 added Little's law (section 3.2), the five types of GPU
communication (section 3.3, which backup slide 170 already shows) and seven places that draw on the course notes
of the UCCL project. The slides on NIXL, on GPUDirect RDMA and on the queueing example were compared with the new
text and agree with it. Little's law and the course are not on a slide. Slide 67 and the remarks on the verbs provider on slides 68 and 165 describe the blob
channel after the fix of November 26 (commits 9ae6c93, 0c4c93e and 5b0e9a7).

Version 11 adds three slides in part V on how the cache gets from the memory of a GPU to the network (71 to
73), and one backup slide with the five types of such communication from the literature (170). See "From GPU
memory to the network card" below. Every slide after 70 has moved by three, and the slide numbers in this
file are those of version 11.

Version 10 added two slides in part VII: TurboQuant as Google presents it (96), and our quantizer with what
differs (97). Since then slide 95 says "the scheme of TurboQuant: rotate a vector, then round each coordinate"
where it said "the rotation and the scalar quantizer of TurboQuant", because our rotation is built
differently. See "TurboQuant and ours" below.

Version 9 added ten slides. Four are pictures from everyday life that stand before a proof (see below), and
six are on NUMA (75 to 80), which follow section 5.6 of the thesis: where the registered memory of the pool
lies on a server with two processor sockets, what a NUMA-aware pool would do, and why this cannot be measured
on the four servers. Like the thesis, they describe a design that is not implemented.
