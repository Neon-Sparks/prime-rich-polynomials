// Builds the plain-language summary as a Word file, and exports the shared data for build_paper.js.
//   node build_report.js        (run "python make_figures.py" first; both from the report folder)
// Text is written here; chart data comes from data.json and the pictures from figures/ and ../results/.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType,
  BorderStyle, AlignmentType, ImageRun, LevelFormat, PageBreak, Footer, Header, PageNumber, PageOrientation,
  Bookmark, InternalHyperlink,
} = require("docx");

const HERE = __dirname;
const RES = path.join(HERE, "..", "results");
const FIG = path.join(HERE, "figures");
const DATA = JSON.parse(fs.readFileSync(path.join(HERE, "data.json"), "utf8"));
const T = DATA.titanic || null;                       // roof formula at 1,002 digits, if that run has finished
const CONTENT = 9026;                                 // A4 with 1-inch margins, in twentieths of a point
const WIDE = 13958;                                   // the same page turned sideways
const INK = "0B0B0B", INK2 = "52514E", RULE = "C3C2B7", SHADE = "F0EFEC", ACCENT = "2A78D6";
const FONT = "Calibri", MONO = "Consolas";
const fmt = (x, d = 0) => Number(x).toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });

// ---------- small helpers ----------
const clean = (b) => { const { heading, ...rest } = b; return rest; };
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|`[^`]+`|\^\{[^}]+\}|_\{[^}]+\})/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...clean(base) }));
    const t = m[0];
    if (t.startsWith("**")) out.push(...runs(t.slice(2, -2), { ...base, bold: true }));
    else if (t.startsWith("`")) out.push(new TextRun({ text: t.slice(1, -1), ...clean(base), font: MONO, ...(base.size || !base.heading ? { size: (base.size || 22) - 2 } : {}) }));
    else if (t.startsWith("^{")) out.push(new TextRun({ text: t.slice(2, -1), ...clean(base), superScript: true }));
    else out.push(new TextRun({ text: t.slice(2, -1), ...clean(base), subScript: true }));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...clean(base) }));
  return out;
}

const toc = [];
let anchorN = 0;
function heading(level, text, opts = {}) {
  const id = `sec_${++anchorN}`;
  if (level <= 2) toc.push({ level, text: text.replace(/`/g, ""), id });
  return new Paragraph({
    heading: [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3][level - 1],
    pageBreakBefore: !!opts.newPage,
    children: [new Bookmark({ id, children: runs(text, { heading: true }) })],
  });
}
const h1 = (t, o) => heading(1, t, o), h2 = (t, o) => heading(2, t, o), h3 = (t, o) => heading(3, t, o);
const p = (text, o = {}) => new Paragraph({ children: runs(text, o.run || {}), spacing: { after: 140, line: 288 }, ...o.para });
const bullets = (items) => items.map((t) => new Paragraph({
  numbering: { reference: "bullets", level: 0 }, children: runs(t), spacing: { after: 80, line: 288 },
}));
let stepsInstance = 0;
function steps(items) {
  const instance = ++stepsInstance;
  return items.map((t) => new Paragraph({
    numbering: { reference: "steps", level: 0, instance }, children: runs(t), spacing: { after: 80, line: 288 },
  }));
}
const note = (text) => new Paragraph({
  children: runs(text), spacing: { before: 120, after: 200, line: 288 }, indent: { left: 200, right: 200 },
  shading: { type: ShadingType.CLEAR, fill: "EEF4FB", color: "auto" },
  border: { left: { style: BorderStyle.SINGLE, size: 18, color: ACCENT, space: 8 } },
});
const mono = (text, size = 17) => new Paragraph({
  children: [new TextRun({ text, font: MONO, size })], spacing: { after: 100 }, indent: { left: 200 },
});
const code = (lines) => lines.map((t, i) => new Paragraph({
  children: [new TextRun({ text: t, font: MONO, size: 17 })], indent: { left: 200 },
  spacing: { after: i === lines.length - 1 ? 160 : 0 }, shading: { type: ShadingType.CLEAR, fill: "F7F7F5", color: "auto" },
}));

function table(head, rows, weights, opts = {}) {
  const total = opts.total || CONTENT;
  const sum = weights.reduce((a, b) => a + b, 0);
  const w = weights.map((x) => Math.floor((total * x) / sum));
  w[w.length - 1] += total - w.reduce((a, b) => a + b, 0);
  const size = opts.size || 18;
  const line = { style: BorderStyle.SINGLE, size: 4, color: RULE };
  const cell = (t, i, header) => new TableCell({
    width: { size: w[i], type: WidthType.DXA },
    shading: header ? { type: ShadingType.CLEAR, fill: SHADE, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: [new Paragraph({
      children: runs(String(t), { size, bold: header, font: opts.mono && opts.mono.includes(i) && !header ? MONO : undefined }),
      spacing: { after: 0 },
    })],
  });
  return [
    new Table({
      width: { size: total, type: WidthType.DXA }, columnWidths: w,
      borders: { top: line, bottom: line, left: line, right: line, insideHorizontal: line, insideVertical: line },
      rows: [
        new TableRow({ tableHeader: true, cantSplit: true, children: head.map((t, i) => cell(t, i, true)) }),
        ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false)) })),
      ],
    }),
    new Paragraph({ children: [], spacing: { after: 160 } }),
  ];
}

// round 25: general proofs (ECPP) of roof primes; only rows whose certificate was accepted count as proofs
const ECPP = DATA.ecpp && DATA.ecpp.fit && DATA.ecpp.rows && DATA.ecpp.rows.filter((r) => r.certificate_valid).length >= 2
  ? { ...DATA.ecpp, proved: DATA.ecpp.rows.filter((r) => r.certificate_valid).sort((a, b) => a.bits - b.bits) } : null;
// figures in the order they appear; fn("key") gives a figure's number for use in the text
const ORDER = ["progress", "sievedemo", "ulam", "ladder", "gaps", "woven", "size", "published", "sieve", "speed", ...(DATA.deep ? ["sievegain"] : []),
  ...(DATA.trillion && DATA.trillion.stages ? ["deepshare", "deepgain"] : []),
  ...(DATA.trillion && DATA.trillion.stages && DATA.ntt && DATA.ntt.best && DATA.ntt_rate ? ["transform", "bigprime"] : []),
  ...(ECPP ? ["ecpp"] : []), ...(DATA.spiral && DATA.spiral["36A"] && DATA.spiral_map ? ["spiral"] : []),
  ...(DATA.wheel && DATA.wheel.count && DATA.wheel_figure ? ["wheel"] : []), ...(DATA.neighbour && DATA.neighbour["38D"] && DATA.neighbours ? ["neighbours", "grids"] : []),
  ...(DATA.family_compare ? ["family_compare"] : []), ...(DATA.spiral_hunt ? ["spiral_hunt"] : []), ...(DATA.spiral_tuned_fig ? ["spiral_tuned"] : []),
  ...(DATA.wide && DATA.wide.selftest && DATA.wide.sievetest && DATA.wide["53D"] && DATA.wide_fig ? ["wide_spiral"] : []),
  ...(DATA.space1 && DATA.space2 ? ["space_spiral", "space_variations"] : []), ...(DATA.space1 && DATA.space2 && DATA.space3 ? ["space_bending"] : []),
  ...(DATA.step ? ["step_how", "step_results", "neighbour_map"] : []),
  ...(DATA.gpu_step2 && DATA.gpu_step2.exact && DATA.gpu_step2.verdicts && DATA.gpu_step2["55D"] && DATA.step_speed_fig ? ["step_speed"] : []),
  ...(DATA.space_proof && DATA.space_proof.locks && DATA.space_proof.picture ? ["proof_neighbours"] : []),
  ...(DATA.duel && DATA.duel.check && DATA.duel.verdict && DATA.duel.verdict["32"] && DATA.duel.verdict.rerun_104 && DATA.duel.verdict.big2 && DATA.duel.verdict3 && DATA.duel.verdict4 && DATA.duel.exact_32 && DATA.duel.exact_104 ? ["duel_exact"] : []), ...(DATA.pi_primes ? ["pi_primes"] : []), ...(DATA.pattern ? ["pattern_hunt"] : []), ...(DATA.wave_cost ? ["wave_cost"] : []), "walk"];
const EXP = DATA.examples;
const fn = (key) => { const i = ORDER.indexOf(key); if (i < 0) throw new Error("no figure " + key); return i + 1; };
let figN = 0;
function figure(key, file, widthPx, caption) {
  if (fn(key) !== figN + 1) throw new Error(`figure ${key} is out of order`);
  const data = fs.readFileSync(file);
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  figN += 1;
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 60 },
      children: [new ImageRun({
        type: "png", data, transformation: { width: widthPx, height: Math.round((widthPx * h) / w) },
        altText: { title: `Figure ${figN}`, description: caption.replace(/\*\*|`|\^\{|_\{|\}/g, ""), name: `figure${figN}` },
      })],
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { after: 240 },
      children: runs(`**Figure ${figN}.** ${caption}`, { size: 18, color: INK2 }),
    }),
  ];
}
const fig = (name) => path.join(FIG, name), res = (name) => path.join(RES, name);

// ---------- the test register (drives the counts quoted in the text) ----------
const REG = [
  ["1A", "Do pattern-rich rows of k·2^{n} − 1 hold more primes?", "Pass", "Rank correlation 0.53; top tenth of rows has 7.5 times the primes of the bottom tenth"],
  ["1B", "Does that give more primes per test?", "Fail", "16.0 against 16.2 primes per 1,000 tests"],
  ["1C", "Does a row's first half predict its held-back half?", "Pass", "Rank correlation 0.38"],
  ["2A", "Does the pattern score predict real primes (quadratics)?", "Pass", "Rank correlation 0.994"],
  ["2B", "Do we beat Euler's n² + n + 41?", "Pass", "9.27 against 6.64"],
  ["2C", "Is the CPU search a record?", "Fail", "C = 4.66 against 5.367 (paper scale)"],
  ["3A", "Is the GPU search correct?", "Pass", "Matches brute force exactly; rediscovers the 1990 and 2003 formulas"],
  ["3B", "Is it at least 1,000 times faster?", "Pass", "10^{17} values of A a second against 4 × 10^{8}"],
  ["3C", "Does it beat C = 5.36708 below 3.26 × 10^{19}?", "Pass", "C = 5.44145; later certified 5.4415815. 5.36708 was not the highest published value"],
  ["4A", "Is forced-prime mode correct?", "Pass", "Matches brute force and plain Python to 9 figures"],
  ["4B", "C above 5.70 with A below 10^{70}?", "Pass", "C = 5.84198 (numerical; certification not finished)"],
  ["5A", "Does the pattern score work for cubics?", "Pass", "Rank correlation 0.904"],
  ["5B", "Does 3D beat 2D at the same search size?", "Pass", "9.90 against 8.30"],
  ["6A", "Are the six families cyclic as claimed?", "Pass", "All-or-nothing roots at 99.5% of primes or more"],
  ["6B", "Does richness rise 2D to 3D to 4D?", "Pass", "8.30, 9.90, 10.34"],
  ["6C", "Does it keep rising to 5D and 6D?", "Fail", "5D 11.48, but the 6D Gras family 7.73 (cannot dodge 3)"],
  ["7A", "Are the 3D to 5D GPU searches correct?", "Pass", "Zero mismatches in about 40,000 root-count comparisons"],
  ["7B", "Do 3D or 4D beat the certified 2D value at 19 digits or fewer?", "Pass", "3D: 11.85"],
  ["8A", "6D roots = quadratic roots × cubic roots, no exceptions?", "Fail", "9 exceptions in 1,515 cases (coinciding sums); the dodging rule held in all"],
  ["8B", "Does the combined 6D shape beat 5D?", "Pass", "11.57 against 11.48"],
  ["9A", "Is every formula at least 4 times faster than random numbers?", "Pass", "5.2 to 7.8 times"],
  ["9B", "Is any formula method 20% faster than the standard sieve?", "Fail", "0.95 to 1.10 times: a tie"],
  ["10A", "Is the prime walk different from chance?", "Pass", "Largest imbalance 1,012; coin flips 1,208 to 6,884"],
  ["10B", "Can the walk predict the next turn?", "Fail", "49.996% right"],
  ["11A", "Is the constellation pipeline correct?", "Pass", "131 of 131 sextuplets; 400 of 400 clusters proved"],
  ["11B", "Is it 10 times a CPU sieve (CPU test)?", "Fail", "5 times"],
  ["12A", "Is the GPU Fermat test correct?", "Pass", "20,000 of 20,000 at three sizes"],
  ["12B", "Is the pipeline now 10 times a CPU sieve?", "Pass", "About 200 times: 2,112 sextuplets a second"],
  ["13A", "Is the GPU prime factory correct at 100 and 300 digits?", "Pass", "20,000 of 20,000; 300 of 300 pass BPSW"],
  ["13B", "Is it 10 times the one-core champion at every size?", "Pass", "1,400 to 2,970 times"],
  ["14A", "Are 3D to 5D correct on the GPU?", "Pass", "20,000 of 20,000 each"],
  ["14B", "Is 5D 100 times its CPU rate?", "Pass", "2,434 times"],
  ["14C", "Does 5D beat 2D on the GPU at the same size?", "Fail", "0.87 of 2D"],
  ["15A", "Does the woven score match measured richness within 5%?", "Pass", "Within 0.3%"],
  ["15B", "Do two woven shapes beat 10.34?", "Pass", "11.34"],
  ["15C", "Are three woven shapes the richest at their size?", "Pass", "12.48 at 30 to 36 digits"],
  ["16A", "GPU woven search: score within 1% of measured?", "Pass", "Within 0.3%"],
  ["16B", "Does the GPU search beat the CPU search?", "Pass", "12.28 and 13.93 against 11.34 and 12.48"],
  ["17A", "Is the mirror (LLR) test correct?", "Pass", "517 of 517 primes, no composite passed"],
  ["17B", "Is it faster than 2D at every size?", "Fail", "0.53, 1.02, 1.70, 0.99"],
  ["18A", "Is the roof formula's test correct?", "Pass", "20,000 of 20,000 at three sizes"],
  ["18B", "Is it at least 1.5 times 2D from 100 digits up?", "Fail", "2.13, 1.46, 1.52: missed at one size by 0.04"],
  ["19A", "Does a harder search beat 13.96 with three shapes?", "Pass", "14.16"],
  ["19B", "Does a GPU-chosen fourth shape beat that?", "Pass", "15.76"],
  ["19C", "Score within 1% of measured richness?", "Pass", "Within 0.7%"],
  ["20A", "Sieved to 100,000, is every formula within 10% of 20.5?", "Pass", "19.2 to 21.3"],
  ["20B", "Does the sieve add least to the richest formula?", "Pass", "1.3 times for four shapes, 10 times for plain numbers"],
  ["21A", "Does our class-number method reproduce 11.312 and 13.962?", "Pass", "11.3120 and 13.9620"],
  ["21B", "Class-number values within 0.5% of the product scores?", "Pass", "14.1473 against 14.163; 15.7698 against 15.758. Afterwards, 12.2687 for the 27-digit formula"],
];
if (T) {
  const a = T["22A"];
  const okA = a.mismatches === 0 && (a.sieved_mismatches || 0) === 0 && a.proved === a.proof_attempts && a.proof_attempts >= 50;
  const partial = a.mismatches === 0 && (a.sieved_mismatches || 0) === 0 && a.proved === a.proof_attempts;
  REG.push(["22A", "Roof formula at 1,002 digits: verdicts equal Python's, and 50 sampled primes proved?",
    okA ? "Pass" : partial ? "Part" : "Fail",
    `${fmt(a.checked - a.mismatches)} of ${fmt(a.checked)} verdicts agree` + (a.sieved_checked ? ` (plus ${fmt(a.sieved_checked - a.sieved_mismatches)} of ${fmt(a.sieved_checked)} sieved)` : "")
    + `; ${a.proved} of ${a.proof_attempts} proved by PARI, ${a.bpsw_passed} of 50 pass BPSW`]);
  const c = T["22C"].find((r) => r.digits > 300 && r.digits < 320) || T["22C"][1];
  const okC = c.ratio >= 1.15 && T["22C"].every((r) => r.mismatches === 0);
  REG.push(["22C", "Does the squaring shortcut add 15% at 309 digits?", okC ? "Pass" : "Fail",
    T["22C"].map((r) => `${r.digits} digits: ${r.ratio.toFixed(2)} times`).join("; ") + ". Slower at the size the test named, much faster at the largest sizes"]);
}

// ---------- round 16 (proven roof; larger sizes), written from the result files ----------
const PV = DATA.proven ? DATA.proven.rows : null;
const BIG = DATA.big && DATA.big.rows && DATA.big.rows.length === 3 && "23C" in DATA.big ? DATA.big : null;
if (BIG) {
  const r = BIG.rows;
  REG.push(["23A", "Roof program and FFT squaring correct at 2,004, 5,010 and 10,019 digits?", BIG["23A"] ? "Pass" : "Fail",
    `${r.map((x) => 200 - x.verdict_mismatches).join(", ")} of 200 verdicts agree; Python confirms ${r.map((x) => x.prime_verdicts_confirmed + " of " + x.prime_verdicts_checked).join(", ")} GPU primes; FFT exact on ${r.map((x) => 200 - x.fft_wrong_of_200).join(", ")} of 200`]);
  REG.push(["23C", "Is FFT squaring faster than schoolbook at 10,019 digits?", BIG["23C"] ? "Pass" : "Fail",
    r.map((x) => `${fmt(x.digits)} digits: ${x.fft_over_schoolbook.toFixed(2)} of schoolbook speed`).join("; ")]);
}
if (PV) {
  REG.push(["24A", "Is the proven roof correct, and are its primes confirmed independently?", "Pass",
    `20,000 of 20,000 verdicts at three sizes; PARI proved ${PV.reduce((a, x) => a + x.proofs_checked - x.proofs_failed, 0)} of ${PV.reduce((a, x) => a + x.proofs_checked, 0)} sampled primes`]);
  REG.push(["24B", "Are proven primes at least 0.8 as fast as the roof formula's probable ones?", PV.every((x) => x.ratio >= 0.8) ? "Pass" : "Fail",
    PV.map((x) => x.ratio.toFixed(2)).join(", ") + " at " + PV.map((x) => x.digits).join(", ") + " digits"]);
}
const bigPrimes = BIG ? BIG.rows[2].primes : 0;
const round16Plain = () => {
  const out = [h3("Round 16: proven primes, and a first look at bigger ones")];
  if (PV) {
    out.push(p("**A roof formula whose primes are proven.** Our fast primes are \"probable\". A small change of shape, N = 2^{b} − n·2^{a} + 1 with a equal to half of b, lets a theorem from 1878 (Proth's theorem) turn the very same test into a proof: every prime it reports is certain. It works. An independent program confirmed every one of the " + fmt(PV.reduce((a, x) => a + x.proofs_checked, 0)) + " primes we sampled. But the proof did not come free, as we had hoped: proven primes came out at " + Math.min(...PV.map((x) => x.ratio)).toFixed(2) + " to " + Math.max(...PV.map((x) => x.ratio)).toFixed(2) + " of the roof formula's rate, and the pass mark was 0.8 at every size. That is about level with the mirror method. It is kept as a working tool, not as a champion."));
    out.push(...table(["Size of primes", "Proven roof, proven primes a second", "Roof formula, probable primes a second", "Proven / roof"],
      PV.map((x) => [`${x.digits} digits`, fmt(x.proven_primes_per_second), fmt(x.roof_primes_per_second), x.ratio.toFixed(2)]), [1, 1.6, 1.6, 0.8]));
  }
  if (BIG) {
    const r = BIG.rows;
    out.push(p("**Towards big primes.** The roof formula's program was taken to 2,004, 5,010 and 10,019 digits. It ran " + r.map((x) => fmt(x.tests_per_second, x.tests_per_second < 100 ? 1 : 0)).join(", ") + " tests a second at those sizes."
      + (bigPrimes ? ` It found ${bigPrimes} probable prime${bigPrimes > 1 ? "s" : ""} of 10,019 digits, the largest numbers this project has produced. They are \"probable\" primes: each passed our test, and one was re-checked with a stronger test by a separate program, but numbers this long cannot be fully proven on this PC in reasonable time.` : " No prime of 10,019 digits turned up in the one batch that was run.")));
    out.push(p("We also built a first version of FFT squaring, the technique used for record-size primes. It gives exactly the right answers, but on this graphics card it is far slower than the ordinary method at these sizes (" + r.map((x) => x.fft_over_schoolbook.toFixed(2)).join(", ") + " of its speed), as predicted. Its advantage grows with size, and the changeover point lies well above 10,000 digits. So the next step towards big primes is a middle method, not this FFT."));
  } else {
    out.push(p("**Towards big primes.** The run at 2,004 to 10,019 digits had not finished when this draft was built."));
  }
  return out;
};
const round16Tech = () => {
  const out = [h2("10. Round 16: a proven variant, and larger sizes")];
  if (PV) {
    out.push(h3("The proven roof (test 24, `gpu_proven.py`)"));
    out.push(mono("N(m) = 2^b − 3m·2^a + 1,     b = 32·NL,     a = 32·ceil(NL/2),     3m < 2^63.", 18));
    out.push(...bullets([
      "**Proof.** N − 1 = 2^{a}·k with k = 2^{b−a} − 3m < 2^{a}. By Proth's theorem, if 3^{(N−1)/2} ≡ −1 (mod N) then N is prime. b and a are even, so N ≡ 2 (mod 3) for every m, and since N ≡ 1 (mod 4), (3 | N) = (N | 3) = −1: every prime N passes. One exponentiation of b − 2 squarings, the same length as the Fermat test.",
      "**Arithmetic.** 2^{b} ≡ n·2^{a} − 1 with n = 3m. A 64-bit overflow v above 2^{b} is folded as + v·n (four limbs, added ceil(NL/2) limbs up) and − v at the bottom, with carry and borrow run only as far as they live. Squaring is the row-at-a-time method at every size.",
      "**Exponent.** k = 2^{b−a} − n has all bits set above bit 63, so 3^{k} is formed left to right and followed by a − 1 squarings. The result is compared with N − 1 = 2^{b} − n·2^{a}.",
      "**Sieve.** The formula is linear in m: each prime p > 3 removes the one class m ≡ (2^{b} + 1)/(3·2^{a}) (mod p).",
      "**Checks.** GPU verdicts equal Python's `pow(3, (N−1)//2, N) == N−1` on 20,000 of 20,000 candidates at 78, 116 and 309 digits, and on 5,000 more at each size with n near 2^{61}. PARI's `isprime` confirmed 300 of 300 sampled primes at each benchmark size.",
    ]));
    out.push(...table(["Digits", "Proven roof: primes per second", "Roof formula: primes per second", "Ratio", "Tests per second, proven against roof", "Sieve bound, proven and roof"],
      PV.map((x) => [String(x.digits), fmt(x.proven_primes_per_second), fmt(x.roof_primes_per_second), x.ratio.toFixed(2),
        `${(x.proven_tests_per_second / 1e6).toFixed(2)} million against ${(x.roof_tests_per_second / 1e6).toFixed(2)} million`,
        `${fmt(x.proven_sieve_to)} and ${fmt(x.roof_sieve_to)}`]), [0.6, 1.2, 1.2, 0.5, 1.6, 1.1]));
    out.push(p("The pass mark was a ratio of 0.8 at every size; the test failed. At 78 and 106 digits the roof formula uses a product-then-fold squaring that the proven roof does not have; at 184 digits the proven roof ran more tests a second but the short tuning run chose a shallower sieve for it. No further tuning was done. Against the Lucas–Lehmer–Riesel program of section 12 (proven primes at 70, 101, 183 and 301 digits) it is 1.5 times faster at the smallest size and between 0.7 and 0.95 at the others. Proth's theorem is classical and numbers of this binary shape (Solinas primes) are standard; the combination as a GPU prime source is ours as far as we know, and no literature search has been made."));
  }
  if (BIG) {
    const r = BIG.rows;
    out.push(h3("The roof formula at 2,004 to 10,019 digits (test 23, `gpu_big.py`)"));
    out.push(p("At these sizes one whole test would occupy the card for minutes in a single launch, which Windows does not allow. The test is therefore run in slices: each launch does a few dozen squarings for every candidate and leaves the residues in GPU memory. Squaring is the column-wise method of section 9; candidates are sieved to 10^{6} first."));
    out.push(...table(["Digits", "Candidates tested", "Time", "Tests per second", "Probable primes found", "Verdicts against Python (first 200)", "GPU primes confirmed by Python"],
      r.map((x) => [fmt(x.digits), fmt(x.tested), `${fmt(x.seconds)} s`, fmt(x.tests_per_second, x.tests_per_second < 100 ? 1 : 0), String(x.primes),
        `${200 - x.verdict_mismatches} of 200 agree (${x.passed_among_checked} prime)`, `${x.prime_verdicts_confirmed} of ${x.prime_verdicts_checked}`]), [0.7, 0.9, 0.7, 0.8, 0.8, 1.3, 1]));
    out.push(p("Written beforehand: 3,000, 190 and 24 tests a second if the cost grew with the cube of the size from 1,002 digits, and a guess of about 2,000, 100 and 8."
      + (bigPrimes ? ` The 10,019-digit probable primes are 2^{33280} − c for the values of c in Appendix A; ${r[2].bpsw === true ? "the first passes PARI's BPSW test" : r[2].bpsw === false ? "the first FAILED PARI's BPSW test" : "none has been re-checked with BPSW yet"}. They cannot be proved prime with the tools used here.` : "")));
    out.push(h3("A first FFT squaring (test 23C)"));
    out.push(p("Numbers are held as balanced digits in base 2^{16}, many candidates to an array. One squaring is a real FFT of twice the length (cuFFT, double precision), a pointwise square, the inverse transform and rounding; then the fold 2^{b} ≡ c applied twice, and a fixed number of parallel carry passes. It is written as ordinary CuPy array operations, about forty of them per squaring, not as a single kernel."));
    out.push(...table(["Digits", "FFT length", "Candidates per batch", "FFT: microseconds per squaring per candidate", "Schoolbook: the same", "FFT speed as a fraction of schoolbook", "Largest rounding error", "Exact against Python"],
      r.map((x) => [fmt(x.digits), fmt(x.fft_length), fmt(x.fft_batch), x.fft_us_per_squaring.toFixed(2), x.schoolbook_us_per_squaring.toFixed(3),
        x.fft_over_schoolbook.toFixed(3), x.fft_max_rounding_error.toFixed(4), `${200 - x.fft_wrong_of_200} of 200`]), [0.7, 0.7, 0.9, 1.2, 1, 1, 0.9, 0.9], { size: 16 }));
    out.push(p("The FFT version is exact and far slower at all three sizes, as predicted. Its disadvantage shrinks as the numbers grow. A single fused kernel would be several times faster than this prototype, which would still leave the changeover above 10,000 digits on this card. The practical next step for larger primes is therefore a sub-quadratic method that stays in whole-number arithmetic (Karatsuba on top of the present squaring, or a number-theoretic transform), together with a deeper sieve."));
  }
  return out;
};

// ---------- round 17 (deep sieve, Karatsuba) ----------
const DEEP = DATA.deep && "25B" in DATA.deep ? DATA.deep : null;
const KARA = DATA.kara && "26B" in DATA.kara ? DATA.kara : null;
const KFIND = DATA.kara_find || null;
if (DEEP) {
  REG.push(["25A", "Is the deep sieve correct (same survivors, right positions, no prime lost)?", "Pass",
    "Identical to the old sieve at equal depth; 4,000 positions checked; the same 10,917 primes at 309 digits"]);
  REG.push(["25B", "Is the deep sieve 1.3 times faster at 309 and 1,002 digits?", DEEP["25B"] ? "Pass" : "Fail",
    DEEP.rows.map((r) => `${fmt(r.digits)} digits: ${r.ratio.toFixed(2)} times`).join("; ")]);
}
if (KARA) {
  REG.push(["26A", "Does Karatsuba squaring give the same verdicts, confirmed by PARI?", KARA["26A"] ? "Pass" : "Fail",
    KARA.rows.map((r) => `${fmt(r.digits)} digits: ${r.verdict_mismatches} of ${fmt(r.candidates)} differ`).join("; ")]);
  REG.push(["26B", "Is Karatsuba 1.3 times faster at 5,010 and 10,019 digits?", KARA["26B"] ? "Pass" : "Fail",
    KARA.rows.map((r) => `${fmt(r.digits)} digits: ${r.ratio.toFixed(2)} times`).join("; ")]);
}
if (DATA.race && "27B" in DATA.race) {
  REG.push(["27A", "Do GMP on the CPU and the GPU give the same verdicts?", DATA.race["27A"] ? "Pass" : "Fail",
    DATA.race.rows.map((r) => `${r.verdict_mismatches} of ${fmt(r.cpu_tested)} differ at ${fmt(r.digits)} digits`).join("; ")]);
  REG.push(["27B", "Is the GPU at least 20 times faster than GMP on 12 threads at 309 digits?", DATA.race["27B"] ? "Pass" : "Fail",
    DATA.race.rows.map((r) => `${fmt(r.digits)} digits: ${r.ratio.toFixed(1)} times`).join("; ")]);
}
const BACHP = DATA.bach && "28B" in DATA.bach ? DATA.bach : null;
if (BACHP) {
  REG.push(["28A", "Is the ERH bound implemented correctly (paper's table reproduced; four exact values inside their intervals)?", BACHP["28A"] ? "Pass" : "Fail",
    "Four table values reproduced to four places; all four known constants inside their intervals"]);
  REG.push(["28B", "Does the whole ERH interval for the 69-digit quadratic lie above 5.65726388?", BACHP["28B"] ? "Pass" : "Fail",
    `${BACHP.a69.C_low.toFixed(5)} < C < ${BACHP.a69.C_high.toFixed(5)}`]);
}
const lo69 = BACHP ? (2 * BACHP.a69.C_low).toFixed(2) : "", hi69 = BACHP ? (2 * BACHP.a69.C_high).toFixed(2) : "";
const PB = DATA.proven_big && DATA.proven_big.proven ? DATA.proven_big : null;
const P30 = DATA.proven_30k && DATA.proven_30k.proven ? DATA.proven_30k : null;
const PRATE = DATA.proven_rate ? DATA.proven_rate.rows.filter((r) => r.digits > 100000).sort((a, b) => a.expected_hours_per_prime - b.expected_hours_per_prime)[0] : null;
if (PB) {
  REG.push(["29A", "Is the large proven-roof program correct?", "Pass", "Same verdicts as the round 16 program on 24,000 candidates and as PARI on 2,000"]);
  REG.push(["29B", "A proven prime of 10,019 digits within 30 minutes?", "Pass",
    `${PB.proven} found in ${fmt(PB.seconds)} seconds; each confirmed by GMP, by PARI, and by PARI's general prover`]);
}
if (P30) {
  REG.push(["30A", "Is the rebuilt program (shared memory, checkpoints) correct?", "Pass", "Same verdicts as PARI on 2,000 candidates; the same four primes at 10,019 digits"]);
  REG.push(["30B", "A proven prime of 30,209 digits within 60 minutes?", P30.seconds <= 3600 ? "Pass" : "Fail",
    `${P30.proven} found in ${fmt(P30.seconds / 60)} minutes, confirmed by GMP and PARI`]);
}
// round 22: the tuning measurements (each one taken in a fresh run of the program)
const TUNE = DATA.tune && DATA.tune.clean ? DATA.tune.clean : null;
const tuneRow = (nl, batch, kbase, localn) => (TUNE || []).filter((r) => r.limbs === nl && r.batch === batch && r.kbase === kbase && r.localn === localn && r.tpb === 128).slice(-1)[0];
const rateRow = (batch) => DATA.proven_rate ? DATA.proven_rate.rows.filter((r) => r.digits > 100000 && r.batch === batch).slice(-1)[0] : null;
const TGAIN = TUNE && rateRow(4096) && rateRow(8192) ? { before: rateRow(4096), after: rateRow(8192), times: rateRow(8192).tests_per_second / rateRow(4096).tests_per_second } : null;
if (TGAIN) {
  REG.push(["31A", "Is the tuned large-number program still correct?", "Pass", "Same verdicts as the round 16 program on 20,000 candidates and as PARI on 2,000; the same four primes at 10,019 digits"]);
  REG.push(["31B", "Does tuning give at least 1.3 times the speed at 101,108 digits?", TGAIN.times >= 1.3 ? "Pass" : "Fail",
    `${TGAIN.times.toFixed(2)} times: ${TGAIN.after.tests_per_second.toFixed(4)} tests a second against ${TGAIN.before.tests_per_second.toFixed(4)}`]);
}
// round 23: the sieve carried on from a billion to ten trillion
const TR = DATA.trillion && DATA.trillion.stages ? DATA.trillion : null;
const PSV = DATA.proven_sieved && DATA.proven_sieved.proven ? DATA.proven_sieved : null;
const trStage = (to) => TR.stages.filter((s) => s.to === to)[0];
const trWorth = (nl, to) => TR.worth[nl].rows.filter((r) => r.to === to)[0];
const trSecs = (to, nl = "10496") => { const s = trStage(to); return s.seconds_sieve + s.seconds_pack + s.sizes[nl].seconds_residues; };
if (TR) {
  const last = TR.stages[TR.stages.length - 1], w = TR.worth["10496"];
  REG.push(["32A", "Does the deeper sieve make exactly the known number of primes?", TR["32A"] ? "Pass" : "Fail", `${fmt(last.primes_so_far)} primes between 10^9 and 10^13, equal to the known count`]);
  REG.push(["32B", "Are its striking positions right?", "Pass", "180,000 positions equal Python's; 6,000 sampled primes confirmed by PARI"]);
  REG.push(["32C", "Does it strike only composites and keep the known primes?", TR["32C"] ? "Pass" : "Fail",
    `${fmt(TR.sizes["10496"].struck)} strikes at 101,108 digits and as many at two other sizes, every factor confirmed by GMP; six known primes kept`]);
  REG.push(["32D", "Does a sieve to a trillion remove a quarter of the candidates?", Math.abs(trStage(1e12).sizes["10496"].share - 0.25) <= 0.02 ? "Pass" : "Fail",
    `${(100 * trStage(1e12).sizes["10496"].share).toFixed(2)}% removed (theory 25.00%)`]);
  REG.push(["32E", "At least 15% fewer hours per prime at 101,108 digits, sieve time included?", trWorth("10496", 1e12).hours_per_prime_one_batch <= 0.85 * w.hours_per_prime_before ? "Pass" : "Fail",
    `${w.hours_per_prime_before.toFixed(1)} hours to ${trWorth("10496", 1e12).hours_per_prime_one_batch.toFixed(1)}`]);
  REG.push(["32F", "Is a sieve to ten trillion better still at 101,108 digits?", trWorth("10496", 1e13).hours_per_prime_one_batch < trWorth("10496", 1e12).hours_per_prime_one_batch ? "Pass" : "Fail",
    `${trWorth("10496", 1e13).hours_per_prime_one_batch.toFixed(1)} hours against ${trWorth("10496", 1e12).hours_per_prime_one_batch.toFixed(1)}`]);
  if (PSV) REG.push(["32G", "Do the sieved candidates give more proven primes in a batch?", PSV.proven > 4 && PSV.proven === PSV.found_by_gpu ? "Pass" : "Fail",
    `${PSV.proven} proven primes of 10,019 digits in a batch of ${fmt(PSV.tested)}, against 4 before`]);
}
const round23Plain = () => {
  if (!TR) return [];
  const w = TR.worth["10496"], out = [];
  out.push(p("Round 23 made the sieve deeper. Before any expensive test, the program throws out every candidate that some small prime divides, and until now \"small\" meant up to a billion. It now carries on to ten trillion. That removes a further **" + (100 * trStage(1e13).sizes["10496"].share).toFixed(0) + "% of the candidates** (the theory says 30.8%), and each one removed saves a whole test. Every candidate thrown out was checked: the prime recorded against it really does divide it, and none of the primes we had already found was lost."));
  out.push(p("The surprise was how little it costs. Making all " + (trStage(1e12).primes_so_far / 1e9).toFixed(1) + " billion primes between a billion and a trillion, and checking each against our candidates, takes the graphics card about " + (trSecs(1e12) / 60).toFixed(0) + " minutes; ten trillion takes about " + (trSecs(1e13) / 60).toFixed(0) + ". At 100,000 digits the expected time per prime falls from " + w.hours_per_prime_before.toFixed(1) + " hours to **" + trWorth("10496", 1e13).hours_per_prime_one_batch.toFixed(1) + " hours**, with the sieving time included. How deep it is worth going depends on the size of the numbers: about ten billion at 10,000 digits, a trillion at 30,000 digits, ten trillion at 100,000 digits. Beyond that the sieve costs more than the tests it saves."));
  out.push(...figure("deepshare", fig("fig_deepshare.png"), 520, "What the deeper sieve removes, and what it costs. The dots are our measurements and the grey line is what theory predicts. Under each depth is the time the graphics card needs to reach it."));
  out.push(...figure("deepgain", fig("fig_deepgain.png"), 520, "What the deeper sieve is worth at each size of number, with its own time counted. Above the line it pays. Below the line the sieve costs more than the tests it saves."));
  if (PSV) out.push(p("As a final check, one batch of " + fmt(PSV.tested) + " sieved candidates of 10,019 digits was tested. It gave **" + PSV.proven + " proven primes**, where the first batch of the same size in round 20 gave 4. Part of that is luck (9.5 were expected this time and 6.6 the first time), but the four old primes were all found again among the " + PSV.proven + "."));
  return out;
};
// round 24: squaring by an exact transform
const NTT = DATA.ntt && DATA.ntt.best && DATA.ntt_rate ? DATA.ntt : null;
const nttRate = (nl, batch = 8192) => DATA.ntt_rate.rows.filter((r) => r.limbs === nl && r.batch === batch).slice(-1)[0];
// expected hours per prime at 101,108 digits with the sieve to `to`, its time included, one batch of 8,192 paying
const nttHours = (to) => {
  const st = trStage(to), r = nttRate(10496), bits = 32 * 10496;
  const chance = 1.781 * Math.log(1e9) / (bits * Math.log(2)) / (1 - st.sizes["10496"].share);
  return { hours: (trSecs(to) + r.batch / r.tests_per_second) / (r.batch * chance) / 3600, chanceBatch: 1 - Math.exp(-r.batch * chance) };
};
if (NTT) {
  const b = NTT.best, big = nttRate(10496), old = TGAIN ? TGAIN.after.tests_per_second : 0.0747;
  REG.push(["33A", "Is the transform squaring exact?", "Pass", "6,003 squares at 10,019, 30,209 and 101,108 digits all equal Python's"]);
  REG.push(["33B", "Does it take at most two thirds of the present step at 101,108 digits?", NTT["33B"] ? "Pass" : "Fail",
    `${(1 / b["10496"].ratio).toFixed(1)} times faster at 101,108 digits, ${(1 / b["3136"].ratio).toFixed(1)} at 30,209, ${(1 / b["1040"].ratio).toFixed(2)} at 10,019`]);
  REG.push(["33C", "Wired in: same verdicts, and at least 1.3 times the tests per second at 101,108 digits?", big.tests_per_second >= 1.3 * old ? "Pass" : "Fail",
    `Same verdicts on 2,000 candidates and the same ten primes; ${big.tests_per_second.toFixed(3)} tests a second against ${old.toFixed(3)} (${(big.tests_per_second / old).toFixed(2)} times)`]);
}
const round24Plain = () => {
  if (!NTT || !TR) return [];
  const big = nttRate(10496), mid = nttRate(3136), old = TGAIN ? TGAIN.after.tests_per_second : 0.0747, h = nttHours(1e13), out = [];
  out.push(p("Round 24 replaced the multiplication for the largest numbers. Nearly all the work in a test is squaring one huge number, over and over. The method used so far cuts the number in halves again and again. The new one treats the number as a wave: it splits it into its separate frequencies, squares each frequency on its own, and puts the wave back together. For long numbers that takes far fewer steps. We had tried this once (round 16) with decimal arithmetic and it was slow. This version works in whole numbers only, so nothing is ever rounded and the answer is exact, and it was written as a single routine for the graphics card. It was checked against " + "6,003 squares done the ordinary way and matched every time."));
  out.push(p("The result: at 100,000 digits the program now runs **" + big.tests_per_second.toFixed(2) + " tests a second where it ran " + old.toFixed(3) + ", " + (big.tests_per_second / old).toFixed(1) + " times faster**, and at 30,209 digits " + (mid.tests_per_second / 1.7384).toFixed(1) + " times faster. At 10,019 digits it is slower than the present method, so the present method stays in use there. The program with the new squaring gives the same verdicts as before and found the same ten primes."));
  out.push(...figure("transform", fig("fig_transform.png"), 520, "Tests per second with the old multiplication (Karatsuba) and the new one (transform). Both axes are stretched (logarithmic). The new one loses at 10,019 digits and wins from 30,209 digits up."));
  out.push(p("Put together with the deeper sieve, a prime of 100,000 digits is now expected about every **" + h.hours.toFixed(0) + " hours** of running; it was about 40 hours three rounds ago. One batch would take " + big.hours_per_batch.toFixed(0) + " hours and has about a " + (100 * h.chanceBatch).toFixed(0) + "% chance of containing a prime. That run has still not been made."));
  out.push(...figure("bigprime", fig("fig_bigprime.png"), 540, "Expected hours of running for each proven prime of 100,000 digits, after each of the last four rounds. The time spent sieving is included."));
  return out;
};
// the distinct probable primes of 10,019 digits from the roof formula (rounds 16 and 17; listed in the paper's Appendix A)
// round 26: the roof formula itself with the transform squaring and a sieve to 10^12 (gpu_roof_ntt.py).
// The sieve test, the 30,209-digit window and the hunt may not exist yet: each is used only when its data is there.
const RN = DATA.roofntt && DATA.roofntt.selftest && DATA.roofntt.crosscheck ? DATA.roofntt : null;
const RN_RATE = RN && RN.rate ? RN.rate.filter((r) => r.limbs === 3136 && r.batch === 8192).slice(-1)[0] || null : null;
const RN_SIEVE = RN && RN.sievetest && "35C_so_far" in RN.sievetest ? RN.sievetest : null;
const RN_PREP = RN && RN.prepare_3136 && "strikes_with_a_wrong_factor" in RN.prepare_3136 ? RN.prepare_3136 : null;
const RN30 = DATA.roofntt_30k && "35D" in DATA.roofntt_30k && DATA.roofntt_30k.primes ? DATA.roofntt_30k : null;
const RN30_OK = RN30 ? RN30.primes.filter((x) => x.confirmed) : [];
// the distinct probable primes of 10,019 digits from the roof formula (rounds 16, 17 and 26; listed in the paper's Appendix A)
const C10K = [...new Set([...(BIG && BIG.rows[2].prime_c_values ? BIG.rows[2].prime_c_values : []), ...(KFIND ? KFIND.c_values : []), ...(RN ? RN.crosscheck.found : [])])];
const N10K = C10K.length;
const ecppForm = (r) => `2^{${r.bits}} − ${r.c}`;
if (ECPP) {
  const f = ECPP.fit, pr = ECPP.proved;
  REG.push(["34A", "Does PARI's general prover (ECPP) prove roof primes, with certificates that check?", ECPP.rows.every((r) => r.certificate_valid) ? "Pass" : "Fail",
    pr.map((r) => fmt(r.digits)).join(", ") + " digits proved; " + pr.length + " of " + ECPP.rows.length + " certificates accepted by `primecertisvalid`; the largest took " + fmt(pr[pr.length - 1].seconds_proof / 60) + " minutes"]);
  REG.push(["34B", "Is a 10,019-digit proof extrapolated to take at most 7 days on one thread?", Math.max(f.days_from_fit, f.days_from_last_two) <= 7 ? "Pass" : "Fail",
    `Time grows like digits^${f.exponent_all_points.toFixed(1)} (digits^${f.exponent_last_two.toFixed(1)} between the last two sizes); ${f.days_from_fit.toFixed(1)} to ${f.days_from_last_two.toFixed(1)} days extrapolated`]);
}
const round25Plain = () => {
  if (!ECPP) return [];
  const f = ECPP.fit, pr = ECPP.proved, top = pr[pr.length - 1], out = [];
  out.push(p("Round 25 asked a different question: can one of the roof formula's own primes be proven? The proven primes above have a special shape, and that shape is what lets one short calculation prove them. The roof formula's primes have no such shape. For them only a general method works. It is called ECPP (elliptic curve primality proving). It builds a chain of steps. Each step shows that the number is prime if a certain smaller number is prime, and the chain ends at a number small enough to check directly. The chain is saved as a **certificate**, and anyone can check a certificate much faster than it took to make."));
  out.push(p("We used the prover that comes with PARI, on one processor thread. It proved roof primes of " + pr.slice(0, -1).map((r) => fmt(r.digits)).join(", ") + " and " + fmt(pr[pr.length - 1].digits) + " digits, and a separate checking routine accepted every certificate. So **" + ecppForm(top) + " is a proven prime of " + fmt(top.digits) + " digits** of the hard kind. Its proof took " + fmt(top.seconds_proof / 60) + " minutes. Its certificate is saved with the results, so anyone can check it."));
  out.push(p("The catch is how fast the time grows. Each time the length of the number doubles, the proof takes about " + Math.pow(2, f.exponent_all_points).toFixed(0) + " times as long. Carried on to 10,019 digits, that means about **" + f.days_from_fit.toFixed(0) + " to " + f.days_from_last_two.toFixed(0) + " days** of running. The pass mark was one week, so this test failed, as we had predicted. That proof was not attempted, and the " + (N10K || "") + " roof primes of 10,019 digits are still probable primes only. For this kind of prime, finding it is the quick part and proving it is the slow part. That is exactly why the special shape of rounds 20 to 24 counts as the easy kind."));
  out.push(...figure("ecpp", fig("fig_ecpp.png"), 520, "How long a general proof takes, against the length of the prime. Both axes are stretched (logarithmic). Blue dots are our proofs; the dashed line carries the trend on to 10,019 digits, where no proof was made."));
  return out;
};
if (RN) {
  const s = RN.selftest, c = RN.crosscheck;
  REG.push(["35A", "Roof formula with the transform squaring: right at 309 and 2,004 digits, and round 17's nine primes among the first 4,096 at 10,019?", s["35A"] ? "Pass" : "Fail",
    `${s["309_digits"].differ} of ${fmt(s["309_digits"].candidates)} and ${s["2004_digits"].differ} of ${fmt(s["2004_digits"].candidates)} verdicts differ; at 10,019 digits ${s["10019_digits"].found} primes found, not round 17's nine: round 17 had tested other candidates`]);
  REG.push(["35A′", "On the same 4,096 candidates: same verdicts as round 17's program, its nine primes pass, PARI confirms the finds?", c["35A_iii_prime"] ? "Pass" : "Fail",
    `${c.verdicts_differ_from_round_17_program} verdicts differ; ${c.round_17_primes_passing} of 9 pass; PARI confirms ${c.found_confirmed_by_pari} of ${c.found.length}`]);
}
if (RN_RATE) REG.push(["35B", "At least 2.5 tests a second at 30,209 digits?", RN_RATE.tests_per_second >= 2.5 ? "Pass" : "Fail",
  `${RN_RATE.tests_per_second.toFixed(2)} tests a second` + (NTT ? ` (the proven shape: ${nttRate(3136).tests_per_second.toFixed(2)})` : "")]);
if (RN_SIEVE && RN_PREP) {
  const t = RN_SIEVE["10019_digits"];
  REG.push(["35C", "Is the sieve stage from 10^9 to 10^12 right?",
    RN_SIEVE["35C_so_far"] && RN_PREP.strikes_with_a_wrong_factor === 0 && Math.abs(RN_PREP.share_removed - RN_PREP.predicted_share) <= 0.02 ? "Pass" : "Fail",
    `Same strikes as Python: ${RN_SIEVE.stretch.identical ? "yes" : "no"}; wrong factors ${t.strikes_with_a_wrong_factor} and ${RN_PREP.strikes_with_a_wrong_factor}; removed ${(100 * t.share_removed).toFixed(1)}% and ${(100 * RN_PREP.share_removed).toFixed(1)}% (theory 25%); known primes lost: ${t.known_primes_lost.length}`]);
}
if (RN30) REG.push(["35D", "A roof prime of 30,209 digits, confirmed by GMP and by BPSW?", RN30["35D"] ? "Pass" : "Fail",
  `${RN30.confirmed} confirmed of ${RN30.found_by_gpu} found among ${fmt(RN30.tested)} candidates`]);
// round 27: the spiral formula on small numbers (spiral_lab.py)
const SP = DATA.spiral && DATA.spiral["36A"] ? DATA.spiral : null;
const SPV = (k) => SP && SP[k] ? SP[k] : null;
if (SP) {
  const A = SP["36A"], Ls = ["4", "8", "16"].filter((L) => A[L]);
  REG.push(["36A", "Spiral formula: does every prime factor below 100,000 obey the factor law?", A["36A"] ? "Pass" : "Fail",
    `${fmt(Ls.reduce((t, L) => t + A[L].factors_1_mod_4L + A[L].factors_minus1_mod_2L_squared, 0))} factors at L = 4, 8, 16; ${Ls.reduce((t, L) => t + A[L].exceptions, 0)} exceptions`]);
  const B = SPV("36B");
  if (B) REG.push(["36B", "At least 100 times as many primes as a^16 + 1, and at least 0.8 of its richness?", B["36B"] ? "Pass" : "Fail",
    `${fmt(B.spiral_primes)} against ${B.one_variable_primes_same_range} (${fmt(B.times_as_many_primes)} times); richness ${B.spiral_richness.toFixed(2)} against ${B.one_variable_richness.toFixed(2)}`]);
  const C = SPV("36C");
  if (C) REG.push(["36C", "Is (a² + b²)^L always one of the four curve point counts?", C["36C"] ? "Pass" : "Fail",
    `${["4", "8"].reduce((t, L) => t + C[L].norm_power_is_a_point_count, 0)} of ${["4", "8"].reduce((t, L) => t + C[L].primes_tried, 0)} primes`]);
  const D = [["36D", "36D", "Does the first proof step prove 300 primes and no composite?", (x) => `${x.proven} of ${x.primes} proven: it asked for a point order that cannot exist`],
    ["36D2", "36D′", "Corrected proof step: all 300 proven within 40 curves, no composite?", (x) => `${x.proven} of ${x.primes} within 40 curves (${x.average_curves.toFixed(1)} on average); ${x.composites_proven} composites proven`],
    ["36D3", "36D″", "The same with up to 400 curves?", (x) => `${x.proven} of ${x.primes}; the one miss lies on the axis b = 0, where the curve proof cannot work`],
    ["36D4", "36D‴", "Curve proof, and the classical proof on the axis and diagonal: all 300, no composite?", (x) => `${x.proven} of ${x.primes} proven (the hardest needed ${x.most_curves} curves); ${x.composites_proven} of ${x.composites} composites proven`]];
  for (const [k, label, q, txt] of D) { const x = SPV(k); if (x) REG.push([label, q, x[k] ? "Pass" : "Fail", txt(x)]); }
  const E = SPV("36E");
  if (E) REG.push(["36E", "Complex-base arithmetic exact, capacity at least 2^16.3 per word, one-word transform exact?", E["36E"] ? "Pass" : "Fail",
    `${E.a.products - E.a.products_wrong} of ${fmt(E.a.products)} products exact; ${E.b.best.log2_norm.toFixed(2)} bits per word (${E.b.ratio.toFixed(2)} times the roof program); ${E.c.pairs - E.c.pairs_with_a_wrong_coefficient} of ${E.c.pairs} transform products exact`]);
}
const round26Plain = () => {
  if (!RN) return [];
  const s = RN.selftest, c = RN.crosscheck, out = [h3("Round 26: the roof formula at 30,000 digits")];
  out.push(p("Round 26 gave the roof formula itself the two improvements that until now only the proven shape had: the transform squaring and the sieve beyond a billion. Before this, the roof formula stopped at 10,019 digits. Its primes are of the hard kind, so the new ones are probable primes. No quick proof exists for them (round 25)."));
  out.push(p("First the checks. At 309 and 2,004 digits the new program agreed with the old ones on every candidate (" + fmt(s["309_digits"].candidates) + " and " + fmt(s["2004_digits"].candidates) + " of them). One check failed as we had written it. We expected the new program to find round 17's nine primes of 10,019 digits among the first 4,096 candidates, but round 17 had never tested those candidates. The mistake was in our test, not in the program, and the failure stays in the record. A corrected check passed: on the same candidates both programs gave identical answers, all nine old primes pass, and a separate program confirmed all " + c.found.length + " new finds."));
  if (RN_RATE) out.push(p("Speed: at 30,209 digits the program runs **" + RN_RATE.tests_per_second.toFixed(2) + " tests a second**" + (NTT ? ", a little faster than the proven shape (" + nttRate(3136).tests_per_second.toFixed(2) + ")" : "") + ". The pass mark was 2.5."));
  if (RN_SIEVE && RN_PREP) out.push(p("The deeper sieve was checked too. Every candidate it threw out really is divisible by the prime it recorded, it removed " + (100 * RN_PREP.share_removed).toFixed(0) + "% of the candidates at 30,209 digits (theory: 25%), and none of the known primes was lost."));
  else if (RN_SIEVE) {
    const t = RN_SIEVE["10019_digits"], good = RN_SIEVE.stretch.identical && t.strikes_with_a_wrong_factor === 0 && t.known_primes_lost.length === 0;
    out.push(p((good ? "The deeper sieve passed its checks at 10,019 digits: every candidate it threw out really is divisible by the prime it recorded, it removed " + (100 * t.share_removed).toFixed(0) + "% of the candidates (theory: 25%), and none of the known primes was lost."
      : "The deeper sieve did NOT pass all its checks at 10,019 digits.") + " The same check at 30,209 digits had not finished when this draft was built."));
  } else out.push(p("The check of the deeper sieve had not finished when this draft was built."));
  if (RN30) out.push(p(RN30_OK.length ? "In one batch of " + fmt(RN30.tested) + " candidates of " + fmt(RN30.digits) + " digits the program found **" + RN30_OK.length + " probable prime" + (RN30_OK.length > 1 ? "s" : "") + "**, each confirmed by two separate checks on the processor. They are three times as long as our largest earlier primes of this kind. They are probable primes only." : "One batch of " + fmt(RN30.tested) + " candidates of " + fmt(RN30.digits) + " digits contained no probable prime that the processor confirmed."));
  else out.push(p("The hunt for a roof prime of 30,209 digits had not finished when this draft was built."));
  return out;
};
const round27Plain = () => {
  if (!SP) return [];
  const A = SP["36A"], B = SPV("36B"), D4 = SPV("36D4"), E = SPV("36E"), out = [h3("Round 27: a new shape, the spiral formula")];
  out.push(p("Round 27 tried a new idea of our own, on small numbers first. A formula for finding primes has four things on its wish list. It should be **plentiful** (many candidates of any size), **rich** (few small primes can divide them), **cheap** (its arithmetic suits the graphics card) and **certain** (a prime it finds can be proven quickly). Until now each of our formulas had at most two of these."));
  out.push(p("Here is the new formula. Take a point on a square grid, with coordinates a and b, and treat it as one complex number, z = a + bi. Raise it to a power such as 8 or 16; its powers wind outwards in a spiral. Subtract i, and take the squared distance from zero. The result is an ordinary whole number, and that number is the candidate. Every point of the grid gives a candidate, so there are far more of them than in a formula with a single counter." + (DATA.spiral_map ? " Figure " + fn("spiral") + " shows where they are prime." : "")));
  if (DATA.spiral_map) out.push(...figure("spiral", fig("fig_spiral.png"), 440, "Each dot is a point of the grid whose spiral number (power 8) is prime. Orange dots lie on the bottom edge, where the formula becomes the old one-line shape a^16 + 1."));
  out.push(p("Four findings, all on small numbers:"));
  out.push(...bullets([
    "**Rich, as the theory says.** Only certain primes can divide a spiral number. Among " + fmt(["4", "8", "16"].reduce((t, L) => t + (A[L] ? A[L].candidates : 0), 0)) + " grid points, no small factor broke that rule.",
    ...(B ? ["**Plentiful.** Up to " + B.largest_spiral_prime_digits + " digits the spiral gave " + fmt(B.spiral_primes) + " primes, " + fmt(B.times_as_many_primes) + " times as many as the old one-line shape in the same range, and it is just as rich (" + B.spiral_richness.toFixed(2) + " against " + B.one_variable_richness.toFixed(2) + "). But an older two-variable family has about half as many, so this advantage is not ours alone (see below)."] : []),
    ...(D4 ? ["**Certain.** For a spiral prime, one of four related curves has a number of points that is known in advance, and that gives a short proof. With the corrected method all " + D4.proven + " test primes, up to " + D4.digits[1] + " digits, were proven, and none of " + D4.composites + " non-primes was."] : []),
    ...(E ? ["**Cheap.** The numbers can be written with \"digits\" in base z itself. Multiplication then fits the transform with nothing wasted, and each step carries about " + E.b.ratio.toFixed(1) + " times as much as in the roof program."] : []),
  ]));
  out.push(p("Three things went wrong on the way, and all are recorded as failures. Our first proof step asked for something that cannot exist, so the first proof test proved none of the 300 primes. Our explanation of the one prime that the corrected method still missed was also wrong: it lay on the bottom edge of the grid, where the curve proof cannot work and an older proof has to be used. And two pass marks failed on the letter."));
  out.push(p("What round 27 did not show (rounds 30 and 31, below, take it further). Nothing had run on the graphics card, so the speed was only a prediction. The largest prime proven this way had " + (D4 ? D4.digits[1] : 284) + " digits. A proof costs several curve calculations, each roughly ten times a primality test. And there is no sieve yet for a formula with two counters."));
  out.push(p("Only after the tests did we search the literature. The proof idea is known: a 2016 paper by Abatzoglou, Silverberg, Sutherland and Wong covers numbers of exactly this form, with the base fixed and the power growing. A deeper search followed; it is described below."));
  return out;
};
// round 28: a faster prime maker (gpu_wheel.py); round 29: the neighbour rule (neighbour_lab.py)
const WHL = DATA.wheel && DATA.wheel.count && DATA.wheel.same_lists ? DATA.wheel : null;
const NBR = DATA.neighbour && DATA.neighbour["38A"] && DATA.neighbour["38B"] && DATA.neighbour["38C"] ? DATA.neighbour : null;
const NB_KEYS = ["square (x^2 + y^2)", "triangular (x^2 + xy + y^2)", "x^2 + 2y^2", "x^2 + xy + 2y^2", "x^2 + xy + 3y^2", "x^2 + xy + 5y^2", "x^2 + xy + 11y^2", "x^2 + xy + 17y^2", "x^2 + xy + 41y^2"];
const nbSum = (o, f) => NB_KEYS.reduce((t, k) => t + (o && o[k] ? f(o[k]) : 0), 0);
if (WHL) {
  REG.push(["37A", "Does the wheel prime maker make exactly the same primes?", WHL.count.all_equal && WHL.same_lists.all_identical ? "Pass" : "Fail",
    `Counts equal the known ones on ${WHL.count.rows.length} intervals up to 10^12; ${WHL.same_lists.rows.filter((r) => r.identical).length} of ${WHL.same_lists.rows.length} slices give identical lists`]);
  if (WHL["37B"] && WHL.time_old && WHL.time_new) REG.push(["37B", "Is it at least 1.5 times faster, from 10^9 to 10^11?", WHL["37B"].pass ? "Pass" : "Fail",
    `${WHL["37B"].times_faster.toFixed(2)} times: ${fmt(WHL.time_new.seconds, 1)} s against ${fmt(WHL.time_old.seconds, 1)} s`]);
  if (WHL.downstream && "37C" in WHL.downstream) REG.push(["37C", "Does the roof formula's deeper sieve strike the same candidates with it?", WHL.downstream["37C"] ? "Pass" : "Fail",
    `${fmt(WHL.downstream.struck_with_new_maker)} and ${fmt(WHL.downstream.struck_with_present_maker)} of ${fmt(WHL.downstream.candidates)} struck`]);
}
if (NBR) {
  const A = NBR["38A"], B = NBR["38B"], C = NBR["38C"];
  const good = NB_KEYS.filter((k) => C[k] && C[k].primes), bad = NB_KEYS.filter((k) => C[k] && !C[k].primes);
  REG.push(["38A", "Neighbour rule: are the curve point counts the norms of the neighbours, on all nine grids?", A["38A"] ? "Pass" : "Fail",
    `${fmt(nbSum(A, (r) => r.counts_equal_neighbour_norms))} of ${fmt(nbSum(A, (r) => r.primes))}`]);
  REG.push(["38B", "Does the factor law hold on all nine grids?", B["38B"] ? "Pass" : "Fail",
    `${fmt(nbSum(B, (r) => r.factors_1_mod_wL + r.factors_dividing_twice))} factors, ${nbSum(B, (r) => r.exceptions)} exceptions`]);
  REG.push(["38C", "All primes proven and no composite, on all nine grids?", bad.length ? "Fail" : "Pass",
    bad.length ? `The grid ${bad.map((k) => k.replace(/\^2/g, "²")).join(", ")} has no primes: its formula always factors` : "all nine grids"]);
  REG.push(["38C′", "The same on the eight other grids?", C["38C"] && good.every((k) => C[k].proven === C[k].primes && C[k].composites_proven === 0) ? "Pass" : "Fail",
    `${fmt(nbSum(C, (r) => r.proven || 0))} of ${fmt(nbSum(C, (r) => r.primes || 0))} proven; ${nbSum(C, (r) => r.composites_proven || 0)} of ${fmt(nbSum(C, (r) => r.composites || 0))} composites proven`]);
}
const round28Plain = () => {
  if (!WHL) return [];
  const rows = WHL.count.rows, top = rows[rows.length - 1], out = [h3("Round 28: a faster prime maker")];
  out.push(p("The deeper sieve spends most of its time making the primes it sieves with. Round 28 rebuilt that part in the best-known form of the old Sieve of Eratosthenes. It never stores multiples of 2, 3 or 5, so one byte holds a block of 30 numbers. It copies in the pattern of 7, 11 and 13 instead of striking them one by one. It made exactly the same primes as before: " + fmt(top.primes) + " between a hundred billion and a trillion, the known number, and identical lists on three test slices."));
  if (WHL["37B"] && WHL.time_old && WHL.time_new) out.push(p("Timed fairly, each in a fresh run with nothing else on the graphics card, it is **" + WHL["37B"].times_faster.toFixed(1) + " times faster** (" + fmt(WHL.time_new.seconds, 1) + " seconds against " + fmt(WHL.time_old.seconds, 1) + ")."));
  else out.push(p("A first timing, taken while the graphics card was busy with another job, already shows it " + (DATA.wheel_figure ? "about " + (DATA.wheel_figure.rows[0].seconds / DATA.wheel_figure.rows[1].seconds).toFixed(1) + " times faster (Figure " + fn("wheel") + ")" : "faster") + ". The fair timing had not been run when this draft was built."));
  if (DATA.wheel_figure) out.push(...figure("wheel", fig("fig_wheel.png"), 500, DATA.wheel_figure.fair ? "Time to make the primes, old maker and new one, timed fairly." : "Time to make the primes up to a trillion, old maker and new one. The new one was timed while the card was shared with another job, so the real gap is larger."));
  out.push(p("What it buys is modest: making primes is a small part of a many-hour test run at 100,000 digits."));
  return out;
};
const round29Plain = () => {
  if (!NBR || !DATA.neighbour["38D"]) return [];
  const D = DATA.neighbour["38D"], C = NBR["38C"], out = [h3("Round 29: the neighbour rule, and eight sibling grids")];
  const total = nbSum(D, (r) => r.primes);
  out.push(p("Why can a spiral prime be proven so easily? On the number line every number has two neighbours, one below and one above. The old proofs of primality work when one of the neighbours splits completely into small factors. A point on the square grid has four neighbours, and on the triangular grid six. The rule we tested says that the possible point counts of the grid's special curve, for a prime N, are exactly the sizes of those neighbours (Figure " + fn("neighbours") + "). The spiral formula simply makes sure that one neighbour is a perfect power, which is easy to factor."));
  out.push(...figure("neighbours", fig("fig_neighbours.png"), 540, "Two neighbours on the number line, four on the square grid, six on the triangular grid, with a real example underneath."));
  out.push(p("The rule held in all " + fmt(nbSum(NBR["38A"], (r) => r.primes)) + " cases tried, on all nine special grids. It is surely known to experts: it is the idea behind the general proof method ECPP. It means the spiral trick works on other grids too. Six of them belong to Euler's lucky numbers 2, 3, 5, 11, 17 and 41, the constants of the formulas n² + n + 41 and its relatives that started this project. One grid cannot work: there the formula always splits into two factors, and we had wrongly claimed nine grids instead of eight. On the eight that work, all " + fmt(nbSum(C, (r) => r.primes || 0)) + " test primes were proven and no non-prime was. Below 10^{40} the eight grids together give " + fmt(total) + " primes (Figure " + fn("grids") + ")."));
  out.push(...figure("grids", fig("fig_grids.png"), 540, "Primes below 10^40 on each grid. Orange: the grids of Euler's lucky numbers. One grid has none, because its formula always factors."));
  return out;
};
const deepSearchPlain = () => {
  const F = SP && SP["36F"] ? SP["36F"] : null, B = SP && SP["36B"] ? SP["36B"] : null;
  if (!F || !B) return [];
  const out = [h3("A deeper search of the literature")];
  out.push(p("A separate, deeper search looked for the spiral formula in print. It did not find the family itself, with the power fixed and the point moving over the grid. It did find that the proof idea is known (the 2016 paper above), that each piece of the arithmetic has been used before, and that some neighbouring cases are known. Several sources behind paywalls could not be read. So this is not proof that the idea is new; the authors of the 2016 paper could settle it."));
  out.push(p("It also corrected us. An older two-variable family, a^16 + b^16 (Björn and Riesel, 1998), also has many more primes than the one-line shape. In the same range it has " + fmt(F.primes) + " primes against the spiral's " + fmt(B.spiral_primes) + ": the spiral has about twice as many, not a thousand times (Figure " + fn("family_compare") + "). What the older family lacks, as far as the search found, is a short proof for its primes."));
  out.push(...figure("family_compare", fig("fig_family_compare.png"), 540, "Primes in the same size range for three families. The axis is stretched (logarithmic). Only the spiral formula comes with a built-in proof."));
  return out;
};
// rounds 30 and 31: the spiral formula on the graphics card (gpu_spiral.py) and the proof with no search (spiral_proof.py).
// 39F (iii) and the 46,000-digit hunt (40B) may not have finished: each is used only when its data is there.
const SG = DATA.spiral_gpu || null;
const S4 = DATA.spiral4096 && "39D" in DATA.spiral4096 ? DATA.spiral4096 : null;
const SPF = DATA.spiral_proof || null;
const SIX = SPF && SPF.six && "39F_iii" in SPF.six ? SPF.six : null;
const S8 = DATA.spiral8192 && "40B" in DATA.spiral8192 ? DATA.spiral8192 : null;
const S8F = DATA.spiral8192_found && DATA.spiral8192_found.found ? DATA.spiral8192_found : null;
const SGRATE = SG && SG.rate ? SG.rate.filter((r) => r.L === 4096 && r.batch === 8192).slice(-1)[0] || null : null;
const ROOF24 = RN && RN.rate ? RN.rate.filter((r) => r.limbs === 2496 && r.batch === 8192).slice(-1)[0] || null : null;
const S4P = S4 ? S4.primes.filter((x) => x.proven) : [];
const S8P = S8 ? S8.primes.filter((x) => x.proven) : [];
if (SG && SG.selftest) {
  const t = SG.selftest;
  REG.push(["39A", "Spiral formula on the graphics card: squarings exact, and verdicts equal GMP's?", t["39A"] ? "Pass" : "Fail",
    `${t.squarings_L256.pairs - t.squarings_L256.wrong} of ${t.squarings_L256.pairs} and ${t.squarings_L4096.pairs - t.squarings_L4096.wrong} of ${t.squarings_L4096.pairs} squarings exact; ${t.verdicts_L16.differ} of ${fmt(t.verdicts_L16.candidates)} and ${t.verdicts_L256.differ} of ${fmt(t.verdicts_L256.candidates)} verdicts differ`]);
}
if (SGRATE && ROOF24) REG.push(["39B", "At least 1.3 times the roof formula's tests per second at about 24,000 digits?", SGRATE.tests_per_second >= 1.3 * ROOF24.tests_per_second ? "Pass" : "Fail",
  `${SGRATE.tests_per_second.toFixed(2)} against ${ROOF24.tests_per_second.toFixed(2)}: ${(SGRATE.tests_per_second / ROOF24.tests_per_second).toFixed(2)} times (predicted 1.5)`]);
if (SG && SG.sieve_4096) {
  const v = SG.sieve_4096;
  REG.push(["39C", "Is the spiral sieve right at L = 4,096?", v["39C"] ? "Pass" : "Fail",
    `${fmt(v.left)} of ${fmt(v.candidates)} left; ${v.strikes_with_a_wrong_factor} wrong strikes; share ${v.share_left.toFixed(4)} against ${v.predicted_share_left.toFixed(4)} predicted`]);
}
if (S4) REG.push(["39D", "Proven primes of about 24,000 digits from one batch?", S4["39D"] ? "Pass" : "Fail",
  `${S4.found_by_gpu} found in ${fmt(S4.tested)} candidates, ${S4.proven} proven (${fmt(Math.min(...S4P.map((x) => x.digits)))} to ${fmt(Math.max(...S4P.map((x) => x.digits)))} digits)`]);
if (SG && SG.prooftest) REG.push(["39E", "Division-free proof: all 300 primes proven, no composite?", SG.prooftest["39E"] ? "Pass" : "Fail",
  `${SG.prooftest.proven} of ${SG.prooftest.primes} proven (${SG.prooftest.average_curves.toFixed(1)} curves on average); ${SG.prooftest.composites_proven} composites`]);
if (SPF && SPF.count && SPF.small && SIX) REG.push(["39F", "The plain curve always right; proofs with at most 1.5 curves on average; the six re-proven with 9 curves or fewer?",
  SPF.count["39F_i"] && SPF.small["39F_ii"] && SIX["39F_iii"] ? "Pass" : "Fail",
  `Point counts right for ${fmt(["4", "8", "16"].reduce((t, L) => t + (SPF.count[L] ? SPF.count[L].count_equals_norm_power : 0), 0))} primes; ${SPF.small.average_curves.toFixed(2)} curves on average; the six with ${SIX.curves_in_total} curves in total`]);
if (SG && SG.sieve_8192) {
  const v = SG.sieve_8192;
  REG.push(["40A", "Is the spiral sieve right at L = 8,192?", v["39C"] ? "Pass" : "Fail",
    `${fmt(v.left)} of ${fmt(v.candidates)} left (${fmt(v.digits[0])} to ${fmt(v.digits[1])} digits); share ${v.share_left.toFixed(4)} against ${v.predicted_share_left.toFixed(4)}`]);
}
if (S8) REG.push(["40B", "A proven prime of at least 44,000 digits?", S8["40B"] ? "Pass" : "Fail",
  `${S8.found_by_gpu} found in ${fmt(S8.tested)} candidates, ${S8.proven} proven`]);
// Round 32: the tuned arithmetic (gpu_spiral2.py). Used only when all four tests have been run.
const S2 = DATA.spiral_tuned && DATA.spiral_tuned.selftest && DATA.spiral_tuned.again && DATA.spiral_tuned["41D"] ? DATA.spiral_tuned : null;
const S2WRONG = S2 ? ["exact_L256", "exact_L4096"].reduce((n, k) => n + S2.selftest[k].square.wrong + S2.selftest[k].square_then_times_3.wrong, 0) : null;
if (S2) {
  const t = S2.selftest, g = S2.again, d = S2["41D"];
  REG.push(["41A", "Tuned spiral arithmetic: every step still exact?", t["41A"] ? "Pass" : "Fail", `${S2WRONG} of 800 steps differ from ordinary arithmetic`]);
  REG.push(["41B", "Tuned spiral arithmetic: verdicts equal GMP's?", t["41B"] ? "Pass" : "Fail",
    `${t.verdicts_L16.differ} of ${fmt(t.verdicts_L16.candidates)} and ${t.verdicts_L256.differ} of ${fmt(t.verdicts_L256.candidates)} verdicts differ`]);
  REG.push(["41C", "Does the tuned routine find the proven primes again?", g["41C"] ? "Pass" : "Fail",
    `all ${g.L4096.proven_primes_in_the_sample + g.L8192.proven_primes_in_the_sample} found; ${g.L4096.verdicts_that_differ + g.L8192.verdicts_that_differ} of ${g.L4096.candidates + g.L8192.candidates} verdicts differ from the untuned routine`]);
  REG.push(["41D", "Tuned spiral at least 1.15 times the untuned and 1.3 times the roof formula?", d["41D"] ? "Pass" : "Fail",
    `${d.tuned.toFixed(2)} tests a second: ${d.tuned_over_untuned.toFixed(2)} times the untuned, ${d.tuned_over_roof.toFixed(2)} times the roof (predicted 1.2 to 1.35 times the untuned)`]);
}
const round30Plain = () => {
  if (!SG || !S4) return [];
  const out = [h3("Round 30: the spiral formula on the graphics card")];
  out.push(p("Round 30 took the spiral formula from small numbers to numbers of about 24,000 digits, on the graphics card. The card never writes the number out. It works only with strings of complex \"digits\" in base z, as planned in round 27, and squares them with one transform. A sieve that uses only the primes the theory allows left " + fmt(SG.sieve_4096.left) + " of " + fmt(SG.sieve_4096.candidates) + " candidates, almost exactly the share the theory predicts. All the checks against ordinary arithmetic agreed."));
  out.push(p("Then one batch of " + fmt(S4.tested) + " candidates. It took " + fmt(S4.seconds / 60) + " minutes and gave **" + S4.found_by_gpu + " primes of " + fmt(Math.min(...S4P.map((x) => x.digits))) + " to " + fmt(Math.max(...S4P.map((x) => x.digits))) + " digits, and all " + S4.proven + " are proven**. Each was also checked by two other programs. Figure " + fn("spiral_hunt") + " shows where they lie on the grid."));
  out.push(...figure("spiral_hunt", fig("fig_spiral_hunt.png"), 480, "The candidates for the spiral formula fill a quarter-ring of the grid. Blue: the batch tested in round 30. Stars: the six proven primes found in it."));
  if (SGRATE && ROOF24) out.push(p("One test failed. We expected the spiral formula to test numbers about 1.5 times as fast as the roof formula at the same size, with a pass mark of 1.3. It managed **" + (SGRATE.tests_per_second / ROOF24.tests_per_second).toFixed(2) + " times** (" + SGRATE.tests_per_second.toFixed(2) + " tests a second against " + ROOF24.tests_per_second.toFixed(2) + "). The transform is half as long, as planned, but the extra work around it costs more than we thought. Nothing had been tuned at that point" + (S2 ? "; round 32, below, tuned it and ran the test again." : ".")));
  out.push(p("The proofs were the slow part: up to " + fmt(Math.max(...S4P.map((x) => x.proof_seconds)) / 60) + " minutes each, because the program tried curves at random until one fitted. That was our own inefficiency, and the next paragraph removes it."));
  return out;
};
const round30bPlain = () => {
  if (!SPF || !SPF.count || !SPF.small) return [];
  const out = [h3("Round 30, an addition: no search for the curve")];
  out.push(p("A proof needs one special curve with the right number of points. The first program tried curves at random, and one in four was right. A classical theorem, which other people have already applied to special cases, says which curve it is. For every prime of the spiral formula it is the same plain curve, y² = x³ − x. We checked this on " + fmt(["4", "8", "16"].reduce((t, L) => t + (SPF.count[L] ? SPF.count[L].primes : 0), 0)) + " small primes: right every time. On 300 test primes the proof now needs just one curve each (it needed " + (SG && SG.prooftest ? SG.prooftest.average_curves.toFixed(1) : "about six") + " on average), and it still proves no non-prime."));
  if (SIX) {
    const t = SIX.rows.reduce((a, r) => a + r.seconds, 0) / SIX.rows.length / 60;
    out.push(p("The six 24,000-digit primes were proven again this way, with " + SIX.curves_in_total + " curves in total (it was " + S4P.reduce((a, x) => a + x.curves_tried, 0) + "), about " + fmt(t) + " minutes each."));
  } else out.push(p("Proving the six 24,000-digit primes again this way had not finished when this draft was built."));
  return out;
};
const round32Plain = () => {
  if (!S2) return [];
  const d = S2["41D"], r = S2.rate, out = [h3("Round 32: the spiral program, tuned")];
  out.push(p("The speed test that failed in round 30 was run again after tuning, and this time it passed. The program was moving the same digits through the graphics card's memory more often than it needed to. Three of those trips were folded into their neighbours; the mathematics did not change. The tuned program tests **" + d.tuned.toFixed(2) + " numbers a second** at about 24,000 digits, where it tested " + d.untuned.toFixed(2) + " before: **" + d.tuned_over_untuned.toFixed(2) + " times as fast**, and " + d.tuned_over_roof.toFixed(2) + " times as fast as the roof formula at the same size (Figure " + fn("spiral_tuned") + ")." + (r.new_8192 && r.old_8192 ? " At about 46,000 digits the gain is " + (r.new_8192.tests_per_second / r.old_8192.tests_per_second).toFixed(2) + " times." : "")));
  out.push(...figure("spiral_tuned", fig("fig_spiral_tuned.png"), 480, "Numbers tested each second before and after tuning the spiral program, with the roof formula for comparison."));
  out.push(p("Before any timing, the tuned program had to give the same answers as before: every step exact, the same verdicts as an independent program on 22,000 candidates, and the seven proven primes of rounds 30 and 31 found again. It did. We had predicted a gain of 1.2 to 1.35 times, so the prediction was too cautious, and we have not measured why the gain is larger. As always, this compares our own programs with each other, not with specialist software."));
  return out;
};
const widePlain = () => {
  if (!WSP) return [];
  const d = WSP["53D"], r = WSP.rate, mid = r["4096_350000000"], out = [h3("Round 43: the spiral formula at any size")];
  out.push(p("Until now the spiral formula could only make numbers in three narrow bands of size, near 13,000, 25,000 and 47,000 digits, with a limited list of candidates in each. The cause was one detail of the program: every piece of the number had to fit a single slot of the graphics card's working space. Round 43 carries each piece in two slots. The formula can then make numbers of **any size from about 15,000 digits up**, with as many candidates as wanted, and its proof is untouched (Figure " + fn("wide_spiral") + ")."));
  out.push(...figure("wide_spiral", fig("fig_wide_spiral.png"), 560, "Left: the sizes the spiral formula can reach with one slot for each piece (three bands) and with two (everything above about 15,000 digits; the striped part has not been run). Right: the speed of the two programs."));
  out.push(p("It is not free. Where both programs can run, at about 25,000 digits, the two-slot program tests **" + d.wide_tests_per_second.toFixed(2) + " numbers a second** against " + d.tuned_tests_per_second.toFixed(2) + " for the tuned one-slot program: " + d.ratio.toFixed(2) + " of its speed. We had asked for at least 0.8 and predicted 0.8 to 1.2, so it passed at the bottom of the range." + (mid ? " At " + fmt(mid.digits) + " digits, a size the old program could not reach at all, it tests " + mid.tests_per_second.toFixed(2) + " a second. Sizes in between the old bands cost more than sizes near them, because the slots are then only partly filled." : "")));
  out.push(p("Before any timing the new program had to be right: " + (WSP.selftest["53A"] && WSP.selftest["53B"] ? "800 steps compared with ordinary arithmetic, none different, and the same verdicts as an independent program on " + fmt(WSP.selftest.verdicts_L16.candidates + WSP.selftest.verdicts_L256.candidates) + " candidates." : "it was not.")));
  if (W53E) out.push(p(W53EP.length ? "A first hunt at the new size tested " + fmt(W53E.tested) + " candidates in " + fmt(W53E.seconds / 60) + " minutes; " + W53E.found_by_gpu + " passed and **" + W53EP.length + " " + (W53EP.length === 1 ? "is a proven prime" : "are proven primes") + " of about " + fmt(Math.max(...W53EP.map((x) => x.digits))) + " digits**, a size between the old bands." : "A first hunt at the new size tested " + fmt(W53E.tested) + " candidates and proved none."));
  else out.push(p("A first hunt for a proven prime of about 35,000 digits had not finished when this draft was built."));
  return out;
};
const round31Plain = () => {
  if (!SG || !SG.sieve_8192) return [];
  const v = SG.sieve_8192, out = [h3("Round 31: about 46,000 digits")];
  out.push(p("Round 31 doubled the power to 8,192, which gives numbers of " + fmt(v.digits[0]) + " to " + fmt(v.digits[1]) + " digits, longer than any prime this project has proven so far. The sieve passed its checks and left " + fmt(v.left) + " candidates."));
  if (S8) out.push(p(S8P.length ? "One batch of " + fmt(S8.tested) + " candidates gave **" + S8P.length + " proven prime" + (S8P.length > 1 ? "s" : "") + " of " + fmt(Math.max(...S8P.map((x) => x.digits))) + " digits" + (S8P.length > 1 ? " and less" : "") + "**, using the curve with no search. The batch took " + fmt(S8.seconds / 60) + " minutes on the graphics card and the proof " + fmt(S8P[0].proof_seconds / 60) + " minutes." + (S8.found_by_gpu < 3 ? " We had predicted about 3 primes in the batch; getting " + S8.found_by_gpu + " is within ordinary luck (about one time in five), but it means the richness at this size rests on a single prime so far." : "") : "One batch of " + fmt(S8.tested) + " candidates gave no proven prime" + (S8.found_by_gpu ? ": " + S8.found_by_gpu + " passed on the card but were not all proven" : "; bad luck was about a 1 in 20 chance") + "."));
  else if (S8F) out.push(p("The graphics card has finished its batch and found " + S8F.found.length + " candidate" + (S8F.found.length === 1 ? "" : "s") + " that pass. Their proofs had not finished when this draft was built."));
  else out.push(p("The hunt itself, one batch of 8,192 candidates, had not finished when this draft was built."));
  return out;
};
// rounds 33 to 42: the space spiral and its relatives, the step-changing spiral, and pi, patterns and waves.
// Every number comes from the result files; test 49E may not have finished and is used only when its record is there.
const SS1 = DATA.space1 || null, SS2 = DATA.space2 || null, SS3 = DATA.space3 || null, TRI = DATA.tri_between || null;
const STEP = DATA.step || null, STP = DATA.step_proof || null, STS = DATA.step_sieve && DATA.step_sieve.test ? DATA.step_sieve.test : null, GST = DATA.gpu_step || null;
const PIP = DATA.pi_primes || null, PAT = DATA.pattern || null, WAV = DATA.wave_cost || null;
// Round 43: the spiral formula with two transform words for each digit. Used once its speed test (53D) is recorded; the hunt (53E) may still be running.
const WSP = DATA.wide && DATA.wide.selftest && DATA.wide.sievetest && DATA.wide["53D"] && DATA.wide_fig ? DATA.wide : null;
const W53E = WSP && WSP["53E"] && "53E" in WSP["53E"] ? WSP["53E"] : null;
const W53EP = W53E ? W53E.primes.filter((x) => x.proven) : [];
// Rounds 44 to 46. Each is used only when its record is there.
const TT = DATA.tri_transform && DATA.tri_transform.exact && DATA.tri_transform.step && DATA.tri_transform.fermat && DATA.tri_transform.count ? DATA.tri_transform : null;
const MCL = DATA.mclaughlin && DATA.mclaughlin.test ? DATA.mclaughlin.test : null;
const ST2 = DATA.gpu_step2 && DATA.gpu_step2.exact && DATA.gpu_step2.verdicts && DATA.gpu_step2["55D"] && DATA.step_speed_fig ? DATA.gpu_step2 : null;
const SPR = DATA.space_proof && DATA.space_proof.locks ? DATA.space_proof : null;
// Round 47 (the full 10,019-digit recheck) and round 48 (the quadratic multiplier for the proven shape).
const FULL10K = DATA.check_big && DATA.check_big.full_10019 ? DATA.check_big.full_10019 : null;
const DUEL = DATA.duel && DATA.duel.check && DATA.duel.verdict && DATA.duel.verdict["32"] && DATA.duel.verdict.rerun_104 && DATA.duel.verdict.big2
  && DATA.duel.verdict3 && DATA.duel.verdict4 && DATA.duel.exact_32 && DATA.duel.exact_104 ? DATA.duel : null;
const ttStrings = TT ? ["L6", "L12", "L48", "L96", "L768", "L3072"].reduce((a, k) => a + TT.exact[k].strings, 0) : 0;
const ttDiffer = TT ? ["L6", "L12", "L48", "L96", "L768", "L3072"].reduce((a, k) => a + TT.exact[k].differ, 0) : 0;
const S49E = GST && GST["49E"] && "49E" in GST["49E"] ? GST["49E"] : null;
const S49EP = S49E && S49E.primes ? S49E.primes.filter((x) => x.proof === "PROVEN") : [];
const vrd = (b) => (b ? "Pass" : "Fail");
const sumL = (o, f) => ["L4", "L8", "L16"].reduce((t, k) => t + (o && o[k] ? f(o[k]) : 0), 0);
if (SS1) {
  if (SS1.law) REG.push(["42A", "Space spiral: does every prime factor obey the factor law?", vrd(SS1.law["42A"]),
    `${fmt(sumL(SS1.law, (r) => r.factors_1_mod_4L + r.factors_minus1_mod_2L_dividing_twice))} factors in ${fmt(sumL(SS1.law, (r) => r.pairs))} numbers at L = 4, 8, 16; ${sumL(SS1.law, (r) => r.exceptions)} exceptions`]);
  if (SS1.rich) REG.push(["42B", "As rich as the old spiral, with at least 1,000 times the candidates?", vrd(SS1.rich["42B"]),
    `share of primes ${SS1.rich.share_ratio.toFixed(3)} of the old formula's; ${fmt(SS1.rich.times_as_many_candidates)} times the candidates`]);
  if (SS1.arith) REG.push(["42C", "The same wrap-around arithmetic, with a carry multiplied by w?", vrd(SS1.arith["42C"]),
    `0 wrong products, but ${SS1.arith.products_L8.carry_never_settled + SS1.arith.products_L16.carry_never_settled} of 400 carries never settled and ${fmt(SS1.arith.verdicts_L8.differ)} of ${fmt(SS1.arith.verdicts_L8.candidates)} tests did not finish`]);
  if (SS1.rich_narrow) REG.push(["42B′", "The same with |w| ≤ 0.2·|z|?", vrd(SS1.rich_narrow["42B'"]),
    `share ratio ${SS1.rich_narrow.share_ratio.toFixed(3)}; ${fmt(SS1.rich_narrow.times_as_many_candidates)} times the candidates`]);
  if (SS1.arith_narrow) REG.push(["42C′", "The arithmetic with |w| ≤ 0.2·|z|: every carry settles?", vrd(SS1.arith_narrow["42C'"]),
    `0 wrong; ${SS1.arith_narrow.verdicts_L8.differ} of ${fmt(SS1.arith_narrow.verdicts_L8.candidates)} tests did not finish (a carry flipping sign for ever)`]);
  if (SS1.proof) REG.push(["42D", "Does the curve proof survive for the space spiral? (predicted: no)", vrd(SS1.proof["42D"]),
    `${SS1.proof.with_a_large_enough_known_part} of ${SS1.proof.primes} primes have a large enough known part; best N^${SS1.proof.largest_known_part_as_power_of_N.toFixed(3)} where N^0.5 is needed`]);
}
if (SS2) {
  if (SS2.carry) REG.push(["43A", "A carrying rule that always stops: no wrong verdict, at most 1% flagged?", vrd(SS2.carry["43A"]),
    `${["L8", "L64", "L256"].map((k) => fmt(SS2.carry[k].candidates)).join(", ")} candidates at L = 8, 64, 256; 0 wrong, 0 flagged`]);
  if (SS2.bands) REG.push(["43B", "A band of |w|/|z| at or above 0.4 that works at L = 8 and 64?", vrd(SS2.bands["43B"]), "No wrong verdict in any band; 0.4 to 0.5 works at both sizes; failures are flagged, not wrong"]);
  if (SS2.sieve) REG.push(["43C", "A sieve for a fixed second spiral?", vrd(SS2.sieve["43C"]),
    `${fmt(SS2.sieve.struck)} struck, ${SS2.sieve.strikes_with_a_wrong_factor} wrong; share left ${SS2.sieve.share_left.toFixed(4)} against ${SS2.sieve.predicted_share_left.toFixed(4)}`]);
  if (SS2.twist) REG.push(["43D", "Is the quarter-turn the right twist (plain version at most 0.8 as rich)?", vrd(SS2.twist["43D"]),
    `with the turn ${SS2.twist.quarter_turn.richness.toFixed(2)}; without it ${SS2.twist.no_turn.primes} primes: it always factors`]);
  if (SS2.triangle) REG.push(["43E", "The triangular grid: factor law, and richness within 15%?", vrd(SS2.triangle["43E"]),
    `${SS2.triangle.factor_law.exceptions} exceptions; richness ${SS2.triangle.richness.toFixed(2)} against ${SS2.triangle.square_grid_richness.toFixed(2)}`]);
  if (SS2.four) REG.push(["43F", "Four dimensions: factor law, and richness at least 0.85 of the square grid's?", vrd(SS2.four["43F"]),
    `${SS2.four.factor_law.exceptions} exceptions; richness ${SS2.four.richness.toFixed(2)} against ${SS2.four.square_grid_L8_richness.toFixed(2)}`]);
}
if (TRI) {
  REG.push(["44A", "Triangular grid with a 3 in L: factor law, on 1,000 numbers at each L?", vrd(TRI.law["44A"]),
    `no exception in ${fmt(TRI.law.L6.numbers + TRI.law.L12.numbers + TRI.law.L24.numbers)} numbers; only ${TRI.law.L24.numbers} exist at L = 24, so the test failed on the letter`]);
  REG.push(["44B", "One of the six curves has exactly Norm(z)^L points?", vrd(TRI.proof["44B"]),
    `${TRI.proof.L6.with_a_curve_of_Norm_z_to_the_L_points} of ${TRI.proof.L6.primes} at L = 6, ${TRI.proof.L12.with_a_curve_of_Norm_z_to_the_L_points} of ${TRI.proof.L12.primes} at L = 12`]);
}
if (SS3) {
  const v = [["45A", "45A"], ["45B", "45B"], ["45Bx", "45B′"], ["45C", "45C"], ["45D", "45D"], ["45E12", "45E (pi/6)"], ["45E10", "45E (pi/5)"], ["45F", "45F"], ["45G", "45G"], ["45H", "45H"], ["45I", "45I"], ["45J", "45J"], ["45K", "45K"], ["45L", "45L"]];
  for (const [k, id] of v) {
    const r = SS3[k];
    if (!r) continue;
    REG.push([id, "Bending the space spiral: " + r.label + " (richness at least 0.85 of the space spiral's, factor law kept)?", vrd(r.pass),
      k === "45D" ? `six fans: ${Math.min(...r.fans.map((f) => f.richness)).toFixed(2)} to ${Math.max(...r.fans.map((f) => f.richness)).toFixed(2)}` : `richness ${r.richness.toFixed(2)} (${r.ratio_to_space_spiral.toFixed(2)} of the space spiral's); ${fmt(r.break_the_factor_law)} break the factor law`]);
  }
}
if (STEP) {
  const n = STEP.neighbours, lk = STEP.locked, d = STEP.dodge;
  if (n) REG.push(["46A", "All four neighbours w = z ± 1, z ± i: rich, with the factor law?", vrd(n["46A"]),
    `richness ${["z + 1", "z - 1", "z + i", "z - i"].map((k) => n[k].richness.toFixed(2)).join(", ")}; none breaks the law`]);
  if (lk) REG.push(["46B", "Locked spirals z = 3w + 1: always admissible, rich, arithmetic clean?", vrd(lk["46B"]),
    `${fmt(lk.admissible)} of ${fmt(lk.grid_points)} admissible; richness ${lk.richness.richness.toFixed(2)}; no wrong or flagged verdict`]);
  if (d) REG.push(["46C", "The dodge: no factor 2 or 5, fewer factors 3, 7, 13, 17 than plain sums of two squares?", vrd(d["46C"]),
    `no factor 2, 3, 5, 7, 11, 13, 19, 23, 29 or 41; but 17 divides ${(100 * d.share_divisible.row_of_8["17"]).toFixed(1)}% against ${(100 * d.share_divisible.plain_sums_of_two_squares["17"]).toFixed(1)}%`]);
  if (STEP.steps) REG.push(["46D", "Richness rises with the number of steps, 2 to 16?", vrd(STEP.steps["46D"]),
    ["2", "4", "8", "12", "16"].map((k) => STEP.steps[k].richness.toFixed(2)).join(", ")]);
  if (STEP.block) REG.push(["46E", "A 3 by 3 block at least 1.1 times as rich as a row of nine?", vrd(STEP.block["46E"]),
    `${STEP.block.block_3x3.richness.toFixed(2)} against ${STEP.block.row_of_9.richness.toFixed(2)}, ratio ${STEP.block.ratio.toFixed(2)}`]);
  if (STEP.proof) REG.push(["46F", "One of the four curves has exactly Norm of the product points?", vrd(STEP.proof["46F"]),
    `${STEP.proof.with_a_curve_of_exactly_Norm_of_the_product_points} of ${STEP.proof.primes} primes`]);
  if (STEP.known) REG.push(["46G", "Starting at 1, the primes (m!)² + 1 are exactly OEIS A046029 up to 80?", vrd(STEP.known["46G"]),
    `m = ${STEP.known.start_1_steps_giving_primes.join(", ")}`]);
}
if (STP) {
  if (STP.small) REG.push(["48A", "Step-changing spiral proof: 300 primes proven, no composite, PARI agrees?", vrd(STP.small["48A"]),
    `${STP.small.proven} of ${STP.small.primes} proven; ${STP.small.composites_proven} of ${STP.small.composites} composites; PARI agrees on ${STP.small.pari_isprime_agrees} of ${STP.small.of}`]);
  if (STP["48B"]) REG.push(["48B", "A proven prime of at least 3,000 digits?", vrd(STP["48B"]["48B"]), `z = ${STP["48B"].z[0]} + ${STP["48B"].z[1]}i, ${fmt(STP["48B"].digits)} digits, proven in ${fmt(STP["48B"].proof_seconds)} s`]);
  if (STP["48C"]) REG.push(["48C", "A proven prime of at least 8,000 digits within an hour?", vrd(STP["48C"]["48C"]), `z = ${STP["48C"].z[0]} + ${STP["48C"].z[1]}i, ${fmt(STP["48C"].digits)} digits, ${fmt(STP["48C"].total_seconds / 60, 1)} minutes in all`]);
}
if (STS) {
  REG.push(["49A", "A sieve for the step-changing spiral on the graphics card?", vrd(STS["49A"]),
    `${fmt(STS.struck)} struck, ${STS.strikes_with_a_wrong_factor} wrong; ${STS.left_with_a_missed_factor} missed; the known prime left standing`]);
  REG.push(["49B", "Does the sieve to 10^7 save at least 3 Fermat tests in 10?", vrd(STS["49B"]), `ratio ${STS.ratio.toFixed(2)} (to 10^8: ${STS.ratio_1e8.toFixed(2)})`]);
}
if (GST) {
  if (GST.selftest) REG.push(["49C", "General Montgomery arithmetic on the card: exact, and verdicts equal GMP's?", vrd(GST.selftest["49C"]),
    `0 of 400 squarings wrong; ${GST.selftest.verdicts.differ} of ${GST.selftest.verdicts.candidates} verdicts differ`]);
  if (GST.rate_1500) REG.push(["49D", "Card at least 3 times GMP on 10 processes at about 8,000 digits?", vrd(GST.rate_1500["49D"]),
    `${GST.rate_1500.card_tests_per_second.toFixed(2)} against ${GST.rate_1500.gmp_10_processes_tests_per_second.toFixed(2)} tests a second, ${GST.rate_1500.ratio.toFixed(1)} times, as run (1,024 at once)`]);
  if (S49E) REG.push(["49E", "A proven prime of at least 20,000 digits within 3 hours?", vrd(S49E["49E"]),
    S49EP.length ? `${S49EP.length} proven, largest ${fmt(Math.max(...S49EP.map((x) => x.digits)))} digits; ` + (S49E.seconds_to_first_proof ? `the first after about ${fmt(S49E.seconds_to_first_proof / 60)} minutes, ` : "") + `${fmt(S49E.total_seconds / 60)} minutes in all` : `none proven; ${fmt(S49E.total_seconds / 60)} minutes in all`]);
}
const wideReg = () => {
  if (!WSP) return;
  const t = WSP.selftest, sv = WSP.sievetest, d = WSP["53D"];
  const wrong = ["exact_L256", "exact_L4096"].reduce((a, k) => a + t[k].square.wrong + t[k].square_then_times_3.wrong, 0);
  REG.push(["53A", "Spiral with two transform words for each digit: exact?", vrd(t["53A"]), `${wrong} of 800 results differ from ordinary arithmetic, up to ${fmt(t.exact_L4096.digits_of_N)} digits`]);
  REG.push(["53B", "Same verdicts as GMP?", vrd(t["53B"]), `${t.verdicts_L16.differ} of ${fmt(t.verdicts_L16.candidates)} and ${t.verdicts_L256.differ} of ${fmt(t.verdicts_L256.candidates)} differ`]);
  REG.push(["53C", "A sieve for a window of grid points: right, and as thin as predicted?", vrd(sv["53C"]),
    `${sv.strikes_with_a_wrong_factor} wrong strikes; ${sv.missed_in_sample} missed in ${fmt(sv.sample_left_checked)}; share left ${sv.share_left.toFixed(3)} against ${sv.predicted_share_left.toFixed(3)}`]);
  REG.push(["53D", "At least 0.8 of the tuned spiral's speed at about 24,600 digits?", vrd(d["53D"]),
    `${d.wide_tests_per_second.toFixed(2)} against ${d.tuned_tests_per_second.toFixed(2)} tests a second, ratio ${d.ratio.toFixed(2)}`]);
  if (W53E) REG.push(["53E", "A proven prime of about 35,000 digits, between the old bands?", vrd(W53E["53E"]),
    W53EP.length ? `${W53E.found_by_gpu} passed on the card, ${W53EP.length} proven, largest ${fmt(Math.max(...W53EP.map((x) => x.digits)))} digits` : `${W53E.found_by_gpu} passed on the card, none proven`]);
};
if (PIP) {
  REG.push(["50A", "Pi from the primes by Euler's product over squares, to 7 decimal places?", vrd(PIP["50A"]), `pi = ${PIP.pi_from_squares.toFixed(10)}`]);
  REG.push(["50B", "Pi from which side of 4 the primes fall, to 3 decimal places?", vrd(PIP["50B"]), `pi = ${PIP.pi_from_1_or_3.toFixed(7)}`]);
  REG.push(["50C", "The explicit formula with 269 zeros places every step (mean error < 0.2, 95% within 0.35)?", vrd(PIP["50C"]),
    `mean error ${PIP.average_error.toFixed(3)}; ${PIP["within_0.35"]} of ${PIP.points} points within 0.35`]);
}
if (PAT) {
  REG.push(["51A", "Is the pattern score fair (random: no pattern; cheat: a pattern)?", vrd(PAT["51A"]["51A"]), "random lift " + PAT["51A"]["random numbers"].top_lift.toFixed(3) + "; cheat lift " + PAT["51A"]["cheat: looks at factors from 1,009 to 5,000"].top_lift.toFixed(3) + " at " + Math.round(PAT["51A"]["cheat: looks at factors from 1,009 to 5,000"].top_z) + " standard errors"]);
  REG.push(["51B", "Patterns in the number itself (predicted: none)?", vrd(PAT["51B"]["51B_none_counts"]), "none counts: every lift within 2 standard errors of 1"]);
  REG.push(["51C", "Patterns in the neighbourhood (predicted: none)?", vrd(PAT["51C"]["51C_none_counts"]), "none counts: largest 2.5 standard errors"]);
  REG.push(["51D", "Riemann's waves: lift above 1.5 at first, falling, below 1.05 by 10^7?", vrd(PAT["51D"]["51D"]), "lifts " + PAT["51D"].lifts.map((x) => x.toFixed(2)).join(", ") + ": the pass mark was badly posed"]);
  REG.push(["51D′", "Separation falls at every stage and is below 0.02 at the end?", vrd(PAT["51D_prime"]["51D'"]), PAT["51D_prime"].rows.map((r) => r.separation.toFixed(3)).join(", ")]);
  REG.push(["51E", "Equal separation at equal waves per number?", vrd(PAT["51E"]["51E"]), PAT["51E"].rows.map((r) => r.separation.toFixed(3)).join(", ")]);
}
if (WAV) {
  REG.push(["52A", "A weighting of the same waves at least 0.02 better in AUC?", vrd(WAV["52A"]["52A"]),
    `best gains ${WAV["52A"]["100000-1000000"].gain.toFixed(3)} and ${WAV["52A"]["1000000-10000000"].gain.toFixed(3)}`]);
  REG.push(["52B", "About one bit per wave, the same in every range?", vrd(WAV["52B"]["52B"]), "bits per wave " + WAV["52B"].bits_per_wave.map((x) => x.toFixed(2)).join(", ")]);
  REG.push(["52C", "Half the waves, half the bits?", vrd(WAV["52C"]["52C"]), "bits per wave " + WAV["52C"].bits_per_wave_with_half.map((x) => x.toFixed(2)).join(", ")]);
  wideReg();
  if (TT) {
    REG.push(["54A", "Lengths with a factor 3: does the three-block transform square exactly?", vrd(TT.exact["54A"]), `${ttDiffer} of ${ttStrings} strings differ, up to L = 3,072`]);
    REG.push(["54B", "The whole step, with the carry, agrees with ordinary arithmetic?", vrd(TT.step["54B"]), `${TT.step.L12.wrong + TT.step.L48.wrong} of 200 wrong; ${TT.step.L12.unsettled + TT.step.L48.unsettled} carries unsettled`]);
    REG.push(["54C", "A full test by this arithmetic gives GMP's verdict?", vrd(TT.fermat["54C"]), `${TT.fermat.verdicts_that_differ} of ${TT.fermat.grid_points} differ; ${TT.fermat.probable_primes} probable primes`]);
  }
  if (MCL) REG.push(["55A", "Montgomery's method with B^n − 1 and B^n + 1 (McLaughlin), on the processor: right?", vrd(MCL["55A"]), `${MCL.wrong} of ${fmt(MCL.numbers)} wrong`]);
  if (ST2) {
    const e = ST2.exact, c = ST2.verdicts, v = ST2["55D"];
    REG.push(["55B", "The same on the graphics card: exact?", vrd(e["55B"]), `${e.squarings_3000.wrong + e.squarings_8000.wrong} of ${e.squarings_3000.numbers + e.squarings_8000.numbers} steps wrong`]);
    REG.push(["55C", "Same verdicts as GMP, and as the old program on the seven proven primes' batch?", vrd(c["55C"]),
      `${c.small.differ} of ${c.small.candidates} differ from GMP; ${c.large.known_primes_passing} of ${c.large.known_primes} known primes pass; ${c.large.differ_from_old_program} of ${c.large.candidates} differ from the old program`]);
    REG.push(["55D", "At least 2 times the old program at about 8,400 digits and 1.4 times at about 20,500?", vrd(v["55D"]), `${v["1500"].ratio.toFixed(2)} and ${v["3300"].ratio.toFixed(2)} times`]);
  }
  if (FULL10K) REG.push(["57A", "All 4,096 of the 10,019-digit candidates re-tested on the processor: the card's primes exactly?", vrd(FULL10K["57A"]),
    `${FULL10K.cpu_primes} primes by GMP, ${FULL10K.gpu_primes} on the card; ${FULL10K.missed_by_gpu} missed, ${FULL10K.extra_on_gpu} extra`]);
  if (DUEL) {
    const v = DUEL.verdict, x = DUEL.verdict4, bs = ["B1", "B2", "B3"];
    const span = (nl) => { const r = bs.map((b) => x[nl].against_A[b].best_rate_ratio); return `${Math.min(...r).toFixed(2)} to ${Math.max(...r).toFixed(2)}`; };
    REG.push(["58A", "Quadratic multiplier for the proven shape: constant, sieve and verdicts all right?", vrd(DUEL.check["58A"]), "0 of 100,000 candidates divisible by a prime from 5 to 47; sieve exact both ways; verdicts equal GMP's"]);
    REG.push(["58B", "Primes per test: 2.0 to 2.6 times the counter's with no sieve, equal from depth 1,000 up?", vrd(v["32"]["58B"] && v["104"]["58B"]),
      `no sieve ${v["32"].no_sieve_per_test_ratio.toFixed(2)} and ${v["104"].no_sieve_per_test_ratio.toFixed(2)}; pooled from 1,000 up ${v["32"].pooled_per_test_ratio_from_1000.toFixed(3)} and ${v["104"].pooled_per_test_ratio_from_1000.toFixed(3)} (second run flawed: nested samples)`]);
    REG.push(["58C", "Does the quadratic beat the counter by 5% with all time counted (309 and 1,002 digits)?", vrd(false),
      `309 digits: best against best ${v["32"].best_rate_ratio.toFixed(2)}; the 1,002-digit run was not usable (test time swung by a sixth between batches)`]);
    REG.push(["58D", "The same at 10,019 digits, worked out from measured parts?", vrd(false), "not supported; the first working was wrong (it used another size's constant)"]);
    REG.push(["58B′", "1,002 digits, fresh and larger sample: primes per test within 3%?", vrd(v.rerun_104["58B_prime"]), `ratio ${v.rerun_104.big_sample_ratio.toFixed(3)}, ${v.rerun_104.big_sample_z.toFixed(1)} standard errors`]);
    REG.push(["58C′", "1,002 digits again, both shapes tested in one batch: 5% better?", vrd(v.rerun_104["58C_supported"]), `best against best ${v.rerun_104.best_rate_ratio.toFixed(3)}`]);
    REG.push(["58D′", "10,019 digits, worked out with the right rule: 5% better?", vrd(v.big2["58D_prime_supported"]), `best against best ${v.big2.best_rate_ratio.toFixed(4)}`]);
    REG.push(["58E", "Three methods (linear, quadratic with a random constant, CRT quadratic): is either quadratic 5% better?", vrd(false),
      `best against best at 309 and 1,002 digits: CRT ${DUEL.verdict3["32"].against_A.quadratic.best_rate_ratio.toFixed(2)} and ${DUEL.verdict3["104"].against_A.quadratic.best_rate_ratio.toFixed(2)}`]);
    REG.push(["58F", "The same three with the exact coefficients k = 3(2n+1), 3(n²+n+A), 3(n²+n+A_CRT)?", vrd(false),
      `best against best: C ${x["32"].against_A.C.best_rate_ratio.toFixed(2)} and ${x["104"].against_A.C.best_rate_ratio.toFixed(2)}; B ${span("32")} and ${span("104")}`]);
  }
  if (SPR) {
    const g = DATA.space_gpu;
    if (g && g.selftest && g.sievetest && g.rate && g["56G"]) {
      const t = g.selftest, sv = g.sievetest, h = g["56G"], wr = DATA.wide.rate["4096_350000000"].tests_per_second, sr = g.rate["4096_35000"].tests_per_second;
      const wrong = ["exact_L256", "exact_L4096"].reduce((a, k) => a + t[k].square.wrong + t[k].square_then_times_3.wrong, 0);
      REG.push(["56C", "Space spiral on the graphics card: every step exact?", vrd(t["56C"]), `${wrong} of 500 results differ, up to ${fmt(t.exact_L4096.digits_of_N)} digits`]);
      REG.push(["56D", "Same verdicts as GMP, fewer than 1 in 100 flagged?", vrd(t["56D"]), `${t.verdicts_L16.differ + t.verdicts_L256.differ} of ${fmt(t.verdicts_L16.candidates + t.verdicts_L256.candidates)} differ; ${t.verdicts_L16.flagged + t.verdicts_L256.flagged} flagged`]);
      REG.push(["56E", "The sieve for the locked form: right, and as thin as predicted?", vrd(sv["56E"]), `${sv.strikes_with_a_wrong_factor} wrong strikes; ${sv.missed_in_sample} missed in ${fmt(sv.sample_left_checked)}; share left ${sv.share_left.toFixed(3)} against ${sv.predicted_share_left.toFixed(3)}`]);
      REG.push(["56F", "At least 0.9 of the two-word spiral's speed at about 35,000 digits?", vrd(sr / wr >= 0.9), `${sr.toFixed(2)} against ${wr.toFixed(2)} tests a second, ratio ${(sr / wr).toFixed(2)}`]);
      REG.push(["56G", "Large probable primes from one batch, each confirmed by GMP and BPSW?", vrd(h["56G"]), `${h.found_by_gpu} passed on the card, ${h.confirmed} confirmed, largest ${fmt(Math.max(...h.primes.map((x) => x.digits)))} digits; ${h.flagged} flagged`]);
    }
    const rf = DATA.roof_fold;
    if (rf && rf.exact && rf.speed) {
      const big = rf.speed.squaring.find((x) => x.bits === 33280);
      REG.push(["59A", "The roof-specific reduction (B² ≡ kB − 1) exact on the processor?", vrd(rf.exact["59A"]), `${rf.exact.wrong} of ${fmt(rf.exact.cases)} squarings differ from GMP's`]);
      REG.push(["59B", "Another chat's claimed squaring speeds for it reproduced (within a fifth)?", vrd(rf.speed.squaring.every((x) => x.reproduced)), `at 33,280 bits ${big.ratio.toFixed(2)} times GMP, against ${big.claimed} claimed`]);
      REG.push(["59C", "Its claimed whole-proof speed (3.18 times GMP) reproduced?", vrd(rf.speed.proof.reproduced), `${rf.speed.proof.ratio.toFixed(2)} times; both prove the number`]);
    }
    if (DUEL && DUEL.verdict5 && DUEL.times3) {
      const w = DUEL.verdict5;
      REG.push(["59D", "The linear CRT wheel k = 3(Wn + r): 5% better than the plain counter?", vrd(w["32"].against_A.W["58C_supported"] || w["104"].against_A.W["58C_supported"]),
        `best against best ${w["32"].against_A.W.best_rate_ratio.toFixed(2)} and ${w["104"].against_A.W.best_rate_ratio.toFixed(2)}; ${w["32"].against_A.W.by_depth[0].rate_ratio.toFixed(1)} times with no sieve`]);
      REG.push(["59E", "Do the multiplications by 3 cost more than 5% of a step?", vrd(DUEL.times3["59E"]), `${(100 * DUEL.times3.extra_for_a_step_with_the_multiplication).toFixed(1)}% of a step, ${(100 * DUEL.times3.share_of_a_whole_test).toFixed(1)}% of a test`]);
    }
    const be = DATA.bench;
    if (be && be.agree && be.verdict) {
      const by = (dg) => be.verdict.find((x) => x.digits === dg);
      REG.push(["60A", "Do PRST and PFGW (established programs) agree that our primes are prime?", vrd(be.agree["60A"]), "both prove the 10,019- and 30,209-digit primes; both call the 35,061-digit spiral prime a probable prime"]);
      REG.push(["60C", "Our proven roof at least level (0.8) with the best established rate on this PC?", vrd([10019, 30209, 101108].every((dg) => by(dg).ratio >= 0.8)),
        `ours ÷ PRST: ${by(10019).ratio.toFixed(2)}, ${by(30209).ratio.toFixed(2)} and ${by(101108).ratio.toFixed(2)} at 10,019, 30,209 and 101,108 digits`]);
      REG.push(["60D", "The spiral programs at least level (0.8) with it?", vrd([24604, 35072].every((dg) => by(dg).ratio >= 0.8)),
        `tuned spiral ${by(24604).ratio.toFixed(2)} at 24,604 digits; two-word spiral ${by(35072).ratio.toFixed(2)} at 35,072`]);
    }
    const rsl = DATA.roof_slot, rg = DATA.roof_gpu;
    if (rsl && rsl.exact && rsl.scaled) {
      const e = rsl.exact, sc = rsl.scaled;
      REG.push(["61A", "The roof squared like a spiral, with no fold: exact on the processor?", vrd(e["61A"] === "PASS"),
        `${e.wrong_squarings} of 7,200 squarings differ from GMP; ${e.verdicts.differ_from_gmp} of ${fmt(e.verdicts.numbers)} verdicts differ; ${e.verdicts.called_prime} small primes`]);
      REG.push(["61A′", "Its scaled form, which allows about 170 multipliers where the plain form allows 4: exact?", vrd(sc["61A'"] === "PASS"),
        `${sc.wrong_squarings} of 18,000 squarings differ; ${sc.verdicts.differ_from_gmp} of ${fmt(sc.verdicts.numbers)} verdicts differ; ${sc.usable_k_up_to_509} multipliers up to 509`]);
    }
    if (rg && rg.selftest && rg.verdict) {
      const t = rg.selftest, v = rg.verdict.rows;
      const wrong = ["exact_L256", "exact_L4096"].reduce((a, k) => a + t[k].times_1.wrong + t[k].times_3.wrong, 0);
      REG.push(["61B", "The card program: every step and every verdict equal to GMP's, and the sieve exact?", vrd(t["61B"] === "PASS"),
        `${wrong} of 1,008 steps differ; ${t.verdicts_L64.differ + t.verdicts_L256.differ} of ${fmt(t.verdicts_L64.candidates + t.verdicts_L256.candidates)} verdicts differ, ${t.verdicts_L64.flagged + t.verdicts_L256.flagged} flagged; sieve: ${t.sieve.cells_that_differ_from_a_processor_sieve} cells differ`]);
      REG.push(["61C", "At least 1.5 times the present roof program at both sizes?", vrd(rg.verdict["61C"] === "PASS"),
        v.map((r) => `${r.new_over_present.toFixed(2)} times at ${fmt(r.digits)} digits`).join("; ")]);
      REG.push(["61D", "At least level (0.8) with PRST's best on ordinary Proth numbers, timed the same day?", vrd(v.every((r) => r.new_over_prst >= 0.8)),
        v.map((r) => `${r.new_over_prst.toFixed(2)} at ${fmt(r.digits)} digits (the roof before: ${r.present_over_prst.toFixed(2)})`).join("; ")]);
      const h = rg.hunt_26k;
      if (h && h["61E"]) REG.push(["61E", "Does it find proven primes above 25,000 digits, each confirmed by PRST?", vrd(h["61E"] === "PASS"),
        `${h.primes.length} primes of ${fmt(Math.min(...h.primes.map((x) => x.digits)))} to ${fmt(Math.max(...h.primes.map((x) => x.digits)))} digits from ${fmt(h.tested)} candidates; PRST proves ${h.prst.proved_prime}`]);
      const rt = rg.rate, ps = rg.prst_same_day, mu = DATA.mulrate;
      const tps = (k) => rt[k].tests_per_second, est = (m) => ps[String(m)].best_tests_per_second;
      if (rt["32768_654400_8192"] && ps["654400"]) REG.push(["61F", "Ahead of PRST (1.2) at 197,000 or 394,000 digits, with the program as it stood?",
        vrd(tps("16384_326700_8192") / est(326700) >= 1.2 || tps("32768_654400_8192") / est(654400) >= 1.2),
        `${(tps("16384_326700_8192") / est(326700)).toFixed(2)} and ${(tps("32768_654400_8192") / est(654400)).toFixed(2)}: level, not ahead (after 61I and 62D′: ${(tps("seven_16384_326700_8192_5_128_sorted") / est(326700)).toFixed(2)} and ${(tps("seven_32768_654400_8192_5_128_sorted") / est(654400)).toFixed(2)})`]);
      if (rg.together) REG.push(["61G", "Card and processor at once: at least 1.7 times the better alone?", vrd(rg.together["61G"] === "PASS"),
        `${rg.together.card_tests_per_second.toFixed(3)} + ${rg.together.processor_tests_per_second.toFixed(3)} = ${rg.together.both.toFixed(3)} tests a second at 101,108 digits, ${rg.together.both_over_the_better_alone.toFixed(2)} times`]);
      if (rg.deep && rg.deep["2048_44100"] && rg.deep["8192_167936"]) {
        const a = rg.deep["2048_44100"], b = rg.deep["8192_167936"];
        const bestA = Math.max(...a.rows.map((x) => x.primes_an_hour_against_a_billion)), bestB = Math.max(...b.rows.map((x) => x.primes_an_hour_against_a_billion));
        REG.push(["61H", "A sieve past a billion: every strike true, and at least 5% more primes an hour at 26,500 digits?", vrd(a.exact && b.exact && bestA >= 1.05),
          `${a.strikes_with_a_wrong_divisor + b.strikes_with_a_wrong_divisor} wrong divisors; primes an hour ×${bestA.toFixed(2)} at 26,500 digits, ×${bestB.toFixed(2)} at 101,000`]);
      }
      if (rt["seven_8192_167936_8192_5_128"] && rg.selftest_seven_passes) {
        const g1 = tps("seven_2048_44100_8192_5_128") / tps("2048_44100_8192"), g2 = tps("seven_8192_167936_8192_5_128") / tps("8192_167936_8192");
        REG.push(["61I", "Seven passes over the card's memory in place of nine: exact, and at least 5% faster at both sizes?", vrd(rg.selftest_seven_passes["61B"] === "PASS" && g1 >= 1.05 && g2 >= 1.05),
          `+${(100 * (g1 - 1)).toFixed(1)}% at 26,551 digits, +${(100 * (g2 - 1)).toFixed(1)}% at 101,108`]);
      }
      if (mu && mu["61J"]) REG.push(["61J", "Does the card multiply modulo a 31-bit prime at least 2.2 times as fast as modulo ours?", vrd(mu["61J"] === "PASS"),
        `${mu.products_31_bit_over_64_bit.toFixed(2)} times (I predicted a fail)`]);
      if (rg.selftest_five && rt["5120_100000_8192"]) REG.push(["61L", "Lengths of 5 × a power of two: exact, and at least 1.3 times faster at 60,206 digits?",
        vrd(rg.selftest_five["61B"] === "PASS" && tps("5120_100000_8192") / tps("8192_100000_8192") >= 1.3), `${(tps("5120_100000_8192") / tps("8192_100000_8192")).toFixed(2)} times`]);
      if (mu && mu.transform) REG.push(["61M", "A whole 32-bit transform in two thirds of the time of ours?", vrd(mu.transform["61M"] === "PASS"),
        `${mu.transform.time_32_over_64.toFixed(2)} of the time: slower, so no 32-bit rebuild`]);
      if (rt["seven_1024_16640_16384_5_128_sorted"]) REG.push(["62A", "The new roof at 10,019 digits: at least 1.5 times the present program's 22.2 tests a second?", vrd(tps("seven_1024_16640_16384_5_128_sorted") / 22.2 >= 1.5),
        `${tps("seven_1024_16640_16384_5_128_sorted").toFixed(1)} tests a second, ${(tps("seven_1024_16640_16384_5_128_sorted") / 22.2).toFixed(2)} times; ${(tps("seven_1024_16640_16384_5_128_sorted") / est(16640)).toFixed(2)} of PRST`]);
      if (rt["seven_8192_167936_8192_5_128_sorted"]) {
        const s1 = tps("seven_8192_167936_8192_5_128_sorted") / tps("seven_8192_167936_8192_5_128"), s2 = tps("seven_2048_44100_8192_5_128_sorted") / tps("seven_2048_44100_8192_5_128");
        if (rt["seven_5120_100000_8192_5_128_sorted"] && rg.selftest_five_folded) REG.push(["62E", "Lengths 5 × 2^a with the folded passes: exact, and at least 1.15 times the best power-of-two length at 60,206 digits?",
          vrd(rg.selftest_five_folded["61B"] === "PASS" && tps("seven_5120_100000_8192_5_128_sorted") / tps("seven_8192_100000_8192_5_128_sorted") >= 1.15),
          `${tps("seven_5120_100000_8192_5_128_sorted").toFixed(3)} against ${tps("seven_8192_100000_8192_5_128_sorted").toFixed(3)} tests a second: ${(tps("seven_5120_100000_8192_5_128_sorted") / tps("seven_8192_100000_8192_5_128_sorted")).toFixed(2)} times`]);
        if (rg.hunt_60k && rg.hunt_60k["61E"]) REG.push(["62H", "A whole batch at 60,000 digits on a length of 5 × 2^a: at least one proven prime, each proved by PRST, at the measured rate?",
          vrd(rg.hunt_60k["61E"] === "PASS" && rg.hunt_60k.tests_per_second >= 0.9 * 1.29),
          `${rg.hunt_60k.primes.length} proven primes of ${rg.hunt_60k.primes.map((x) => fmt(x.digits)).join(" and ")} digits in ${(rg.hunt_60k.card_seconds / 60).toFixed(0)} minutes; ${rg.hunt_60k.tests_per_second.toFixed(2)} tests a second`]);
        if (rg.deep && rg.deep["2048_44100_wheel_12"] && rg.deep["2048_44100_slices_11"]) {
          const w = rg.deep["2048_44100_wheel_12"], o = rg.deep["2048_44100"], same = rg.deep["2048_44100_wheel_11"].left_fingerprint === rg.deep["2048_44100_slices_11"].left_fingerprint;
          const tw = w.rows[w.rows.length - 1].sieve_seconds_so_far, to = o.rows[o.rows.length - 1].sieve_seconds_so_far;
          REG.push(["62I", "The faster prime maker in the deep sieve: the same candidates left, and a trillion in at most half the time?", vrd(same && tw <= to / 2),
            `${tw.toFixed(0)} seconds against ${to.toFixed(0)}; ${same ? "the same candidates left" : "DIFFERENT candidates left"}`]);
        }
        if (rg.ours_both) REG.push(["62J", "Our own processor program beside the card: card unslowed, and at least 8% added?", vrd(rg.ours_both["62J"] === "PASS"),
          `card ${rg.ours_both.card_tests_per_second.toFixed(1)} against ${rg.ours_both.card_alone.toFixed(1)} alone; the processor adds ${(100 * rg.ours_both.processor_adds).toFixed(1)}%`]);
        REG.push(["62D′", "Sorting the batch by multiplier: at least 5% faster at both sizes?", vrd(s1 >= 1.05 && s2 >= 1.05),
          `+${(100 * (s1 - 1)).toFixed(0)}% at 101,108 digits, +${(100 * (s2 - 1)).toFixed(0)}% at 26,551; the roof is then ${(tps("seven_8192_167936_8192_5_128_sorted") / est(167936)).toFixed(2)} of PRST at 101,108 digits`]);
      }
    }
    REG.push(["56A", "Is there a lock between the two spirals that makes the space spiral's curve count factor?", vrd(SPR.locks["56A"]),
      `${fmt(SPR.locks.cases_judged)} cases; never more than one small factor, where half the degree was needed`]);
    if (SPR.ecpp) REG.push(["56B", "A general proof (ECPP) of a space-spiral prime of about 2,000 digits within 90 minutes?", vrd(SPR.ecpp["56B"]),
      `${fmt(SPR.ecpp.digits)} digits, ${fmt(SPR.ecpp.proof_seconds / 60)} minutes, certificate ${SPR.ecpp.certificate_valid ? "valid" : "not valid"}`]);
  }
}
const spacePlain = () => {
  if (!SS1 || !SS2) return [];
  const out = [h2("Relatives of the spiral formula")];
  out.push(h3("The space spiral"));
  out.push(p("The user described a picture: a spiral climbing out from the bottom, a second spiral going round it, and whole numbers sitting on flat floors that the spirals pass through. We turned it into a formula. Stack copies of the square grid, one floor per level. A grid point z, raised to higher and higher powers, climbs through the floors as one spiral; a second, smaller point w gives a second spiral, a quarter-turn ahead. The candidate is the squared distance between the two spirals at level L (Figure " + fn("space_spiral") + "). With w = 1 it is the old spiral formula."));
  out.push(...figure("space_spiral", fig("fig_space_spiral.png"), 540, "Two spirals rising through a stack of grids. At level 4 the squared distance between them is 449, a prime."));
  out.push(p("On small numbers it kept the old formula's good habits: the same rule about which primes can divide it, the same richness (" + SS1.rich.richness_new.toFixed(2) + " against " + SS1.rich.richness_old.toFixed(2) + "), and thousands of times as many candidates of a given size. It lost two things. Its quick multiplication needed a new carrying rule, because a carry could go round the ring for ever; a rule that stops after three passes fixed that, with no wrong answer in thousands of tests. And it lost the proof: its primes are only probable primes."));
  if (SS2.twist) out.push(p("Trying variations showed how rigid the shape is (Figure " + fn("space_variations") + "). Without the quarter-turn the number always splits into two factors, so the turn is forced. A triangular grid or a four-dimensional grid works just as well, but not better."));
  out.push(...figure("space_variations", fig("fig_space_variations.png"), 540, "Left: richness of the space spiral and its variations. Right: how often the quick test gives up as the second spiral grows; it never gave a wrong answer."));
  if (SS3) out.push(p("Then thirteen ways of bending it, including several with pi (Figure " + fn("space_bending") + "). Every change that keeps both spirals as exact powers of grid points kept the richness; every change that breaks that lost it. Pi fits in exactly one place: as the angle between the two spirals, where the quarter-turn is pi/2. Anywhere else pi has to be rounded, and rounding gives ordinary numbers."));
  if (SS3) out.push(...figure("space_bending", fig("fig_space_bending.png"), 540, "Thirteen ways of bending the space spiral. Blue keeps the shape's strength; grey loses it."));
  if (TRI) out.push(p("On the triangular grid the old proven formula can also use powers with a factor 3, which would give proven primes at the sizes between the old bands. The mathematics allows it on small numbers, but the program's transform cannot do it as it stands."));
  out.push(p("All of this is close to known ground. In ordinary whole numbers the two-spiral shape is the classical family a^L + b^L; a version on the grid of complex points was not found in one search, which does not make it new."));
  return out;
};
const stepPlain = () => {
  if (!STEP) return [];
  const out = [h3("The step-changing spiral")];
  out.push(p("One bending gave a surprise. Instead of multiplying z by itself again and again, multiply z by its neighbours: z × (z + 1) × (z + 2) × … with m steps, subtract i, and take the squared size. The candidates are about as rich as the space spiral's, and for a reason of their own (Figure " + fn("step_how") + "). Among enough neighbouring grid points one is always a multiple of the small grid primes, so the product is a multiple of them, and the product minus i never is."));
  out.push(...figure("step_how", fig("fig_step_how.png"), 560, "Eight neighbouring grid points. For the primes 2 and 5 one of them is always a multiple, so those primes can never divide the number."));
  out.push(p("Our first explanation of this was incomplete. It is the whole story only for 2 and 5. For other small primes the true reason is finer, and a few, such as 17 and 37, divide these numbers more often than usual (Figure " + fn("step_results") + "). More steps make the numbers richer."));
  out.push(...figure("step_results", fig("fig_step_results.png"), 560, "Left: how often each small prime divides the numbers. Right: richness against the number of steps."));
  out.push(...figure("neighbour_map", fig("fig_neighbour_map.png"), 560, "Where three of the shapes are prime on the same patch of grid points: the old spiral, the neighbouring-point spiral and the step-changing spiral."));
  if (STP && STP["48C"]) out.push(p("Unlike the space spiral, this shape keeps a proof. For each of its primes the plain curve y² = x³ − x has exactly a known number of points, made only of small factors. The proof found a prime of **" + fmt(STP["48B"].digits) + " digits** in under a minute and one of **" + fmt(STP["48C"].digits) + " digits** in " + fmt(STP["48C"].total_seconds / 60) + " minutes, both proven."));
  if (STS && GST) out.push(p("On the graphics card a sieve removed about four candidates in ten before testing, and a new general-purpose multiplication tested numbers correctly. It was not three times as fast as the processor, as we had hoped: " + GST.rate_1500.ratio.toFixed(1) + " times as first run, and a little over three times after changing one setting."));
  if (S49E) out.push(p(S49EP.length ? "The last test of this run found **" + S49EP.length + " proven prime" + (S49EP.length > 1 ? "s" : "") + " of about " + fmt(Math.max(...S49EP.map((x) => x.digits))) + " digits**" + (S49E.seconds_to_first_proof ? ", the first about " + fmt(S49E.seconds_to_first_proof / 60) + " minutes after the start." : ".") : "The last test of this run, a proven prime of 20,000 digits, did not succeed."));
  else out.push(p("The last test, a proven prime of at least 20,000 digits, had found candidates on the graphics card; their proofs had not finished when this draft was built."));
  out.push(p("Its simplest case, starting at 1, is the old sequence (m!)² + 1, which others have proven prime at over a million digits with an ordinary method. The family with a moving start was not found in one search, and its proof uses a published method."));
  return out;
};
const laterPlain = () => {
  if (!TT && !MCL && !SPR) return [];
  const out = [h3("Rounds 44 to 48: loose ends, an outside review and a suggestion tested")];
  if (TT) out.push(p("**Lengths in between.** Round 35 found that on the triangular grid the proven formula could use lengths with a factor 3, which fall between the powers of two, but our program's arithmetic could not do them. Round 44 found a way round it that costs nothing extra: cut the digits into three blocks and treat each triple as one number of a larger kind. A slow program on the processor got every one of " + fmt(ttStrings) + " squarings right, and whole tests agreed with an independent program. It has not been built for the graphics card: since round 43 every size can be reached anyway, and this would only make the in-between sizes up to about a third cheaper."));
  if (ST2) {
    const v = ST2["55D"];
    out.push(p("**The step-changing spiral, tested faster.** Its numbers have no special shape, so each step of its test needed six long transforms. A published method (McLaughlin's) does the same step with seven transforms of half the length or less. On the graphics card it is **" + v["1500"].ratio.toFixed(1) + " times as fast at about " + fmt(v["1500"].digits) + " digits and " + v["3300"].ratio.toFixed(1) + " times at about " + fmt(v["3300"].digits) + "** (Figure " + fn("step_speed") + "), with the same answers as before" + (v["55D"] ? "." : "; that is less than we had asked for at one of the two sizes.")));
    out.push(...figure("step_speed", fig("fig_step_speed.png"), 520, "Numbers tested each second for the step-changing spiral, with the old arithmetic and the new."));
  } else if (MCL) out.push(p("**The step-changing spiral, tested faster.** A published method (McLaughlin's) does each step of its test with seven short transforms where our program used six long ones. It is right on the processor (" + fmt(MCL.numbers) + " of " + fmt(MCL.numbers) + "); its graphics-card tests had not finished when this draft was built."));
  if (SPR) out.push(p("**Can the space spiral's primes be proven?** Not by our method, and we now think we know why. Every proof we have works when the number is one small step away from a product of grid points. The space spiral is one step away from a difference of two spirals, and nothing we can factor. We searched " + fmt(SPR.locks.locks_tried) + " simple rules tying the second spiral to the first, hoping one would bring a product back: none did." + (SPR.ecpp ? " A general-purpose proof still works on small ones: a space-spiral prime of " + fmt(SPR.ecpp.digits) + " digits was proven in " + fmt(SPR.ecpp.proof_seconds / 60) + " minutes" + (SPR.ecpp.certificate_valid ? ", with a certificate that checks." : ".") + " That method slows down very quickly with size, so the large ones stay probable primes." : "") + (SPR.picture ? " Figure " + fn("proof_neighbours") + " shows the difference on three small primes." : "")));
  if (SPR && SPR.picture) out.push(...figure("proof_neighbours", fig("fig_proof_neighbours.png"), 560, "Three small primes, one from each shape, with their four neighbours on the grid. Green: a neighbour that is a product known before any work is done. The space spiral has none."));
  if (FULL10K) out.push(p("**An outside review.** The public repository was given to another AI system for a straight review. It re-ran what it could without a graphics card and its numbers agreed with ours. It also found faults, which were checked against the files and fixed: the front page had set numbers on two different scales side by side, two files were missing, the count of tests could not be checked by hand (there is now a full list, `TEST_TALLY.md`), and one of our own safety checks had been empty: at 10,019 digits we had re-tested a sample that happened to contain no primes. That check was run again in full: all " + fmt(FULL10K.candidates_rechecked) + " candidates, " + FULL10K.cpu_primes + " primes, the same " + FULL10K.gpu_primes + " the graphics card had reported."));
  if (DUEL) {
    const x = DUEL.verdict4;
    out.push(p("**A suggestion from another chat, tested.** Our proven shape steps through its candidates with a plain counter. The suggestion was to step with the roof formula's quadratic instead, with its constant built so that small primes can never divide a candidate, and to keep the proof. It works, and with no sieve at all it finds " + x["104"].against_A.C.by_depth[0].rate_ratio.toFixed(1) + " to " + x["32"].against_A.C.by_depth[0].rate_ratio.toFixed(1) + " times as many proven primes an hour. But a sieve that costs a few thousandths of a second already removes the whole advantage: from a sieve depth of 1,000 up the two are level, and at the deepest sieve the quadratic falls behind on very short jobs, because its sieve takes longer to set up (Figure " + fn("duel_exact") + "). It is round 14's lesson again: richness built into a formula and richness bought by sieving are the same thing, and the sieve is nearly free."));
    out.push(...figure("duel_exact", fig("fig_duel_exact.png"), 580, "Three ways of stepping through the proven shape's candidates. Top: proven primes per hour of graphics-card time at each sieve depth. Bottom: the same as a multiple of the plain counter's; inside the grey band is a tie."));
  }
  return out;
};
const piPlain = () => {
  if (!PIP && !PAT) return [];
  const out = [h2("Pi, patterns and Riemann's waves")];
  out.push(p("The user believes the secret of the primes is tied to pi and that some pattern should predict them. Three rounds looked at this, starting from what is already proven."));
  if (PIP) out.push(p("Pi really is tied to the primes, by theorems from the 1700s and 1800s. From the list of primes below a hundred million alone we worked out pi as " + PIP.pi_from_squares.toFixed(9) + ", against the true 3.141592654. And an exact formula, due to Riemann, rebuilds the primes from waves, with pi written in it (Figure " + fn("pi_primes") + ")."));
  if (PIP) out.push(...figure("pi_primes", fig("fig_pi_primes.png"), 560, "Left: pi worked out from the primes alone, two ways. Right: the primes rebuilt from Riemann's waves."));
  if (PAT) out.push(p("Then a fair test for any pattern. After crossing out small factors, about " + Math.round(100 * PAT.survivors.share_prime) + "% of the numbers near a trillion that are left are prime. A real pattern would pick out the prime ones more often. Thirteen ideas were tried, from the digits of pi to the golden ratio to the number's neighbours: none did better than chance (Figure " + fn("pattern_hunt") + "). Riemann's waves are the one real pattern: they pick the primes out perfectly among small numbers, but each wave costs work and the same waves go blind as the numbers grow."));
  if (PAT) out.push(...figure("pattern_hunt", fig("fig_pattern_hunt.png"), 580, "Left: Riemann's waves spike at the primes. Middle: the same waves see less and less as the numbers grow. Right: other patterns, all within chance."));
  if (WAV) out.push(p("Can the waves be had more cheaply? No. Adding them more cleverly gave almost nothing, and half the waves give half the information. Each wave is worth about a quarter of a yes-or-no answer, wherever it is spent (Figure " + fn("wave_cost") + "). Finding primes by testing is tens of millions of times cheaper."));
  if (WAV) out.push(...figure("wave_cost", fig("fig_wave_cost.png"), 560, "Left: information the waves give in each range, against the number of waves. Right: different ways of adding the same waves hardly differ."));
  out.push(p("All of this is classical mathematics, checked here on one PC; none of it is ours. No pattern cheaper than testing was found."));
  return out;
};
const round20Plain = () => {
  if (!PB) return [];
  const out = [h3("Rounds 20 to 25: proven primes of 10,000 digits and more")];
  out.push(p("Until now our fast primes were only \"probable\". In round 16 we built a variant of the roof formula whose primes are proven by the test itself, but it only reached 309 digits. In round 20 it was given the deep sieve and the faster multiplication, and it found **" + PB.proven + " proven primes of 10,019 digits in " + fmt(PB.seconds) + " seconds**. The proof now costs nothing extra: it runs at " + PB.tests_per_second.toFixed(1) + " tests a second, as fast as the ordinary roof formula at that size."));
  out.push(p("What \"proven\" means here. A theorem from 1878 (Proth's) says that for numbers of this particular shape one calculation settles the matter: if 3 raised to a certain power leaves a certain remainder, the number is prime, with certainty. The graphics card finds the numbers; the calculation is then repeated on the ordinary processor by two unrelated programs, and a third program using a different method agrees. Anyone can repeat it. The largest is:"));
  out.push(mono(PB.primes[0].form, 20));
  if (P30) out.push(p("In round 21 the program was rebuilt to handle much longer numbers and to save its progress as it goes. It then found a proven prime of **" + fmt(P30.digits) + " digits** in " + fmt(P30.seconds / 60) + " minutes: " + P30.primes.filter((x) => x.proven)[0].form + "."));
  if (TGAIN) {
    const a = tuneRow(3136, 4096, 130, 1312), b = tuneRow(3136, 8192, 196, 1568);
    out.push(p("Round 22 added no new method. It measured the program's settings one by one and kept the best: how many numbers it tests at once, and the sizes at which it switches from one way of multiplying to another. Testing 8,192 numbers at once instead of 4,096 was worth about one and a half times; more than that was slower again. A better switch-over point for the multiplication added about a tenth. Together the program is now **" + TGAIN.times.toFixed(1) + " times faster at 100,000 digits**" + (a && b ? ", and " + (b.tests_per_second / a.tests_per_second).toFixed(1) + " times faster at 30,209 digits (" + b.tests_per_second.toFixed(2) + " tests a second against " + a.tests_per_second.toFixed(2) + ")" : "") + ". One lesson for anyone repeating this: each setting has to be timed in a fresh run of the program, because timings taken one after another disagreed by up to a factor of two."));
  }
  if (PRATE) out.push(p("A prime of 100,000 digits is now within reach but is a long job" + (TGAIN ? " (about " + fmt(TGAIN.before.expected_hours_per_prime) + " hours per prime before the tuning)" : "") + ". It has not been attempted. At that size the card manages " + PRATE.tests_per_second.toFixed(3) + " tests a second and about one candidate in " + fmt(1 / PRATE.chance_per_candidate) + " is prime, so one prime is expected about every " + fmt(PRATE.expected_hours_per_prime) + " hours of continuous running, and it could be half or twice that, because finding one is luck."));
  return out;
};
const round17Plain = () => {
  if (!DEEP && !KARA) return [];
  const out = [h3("Round 17: a deeper sieve and a faster way to multiply")];
  if (DEEP) {
    out.push(p("**A much deeper sieve.** Our sieve used to stop at about a million, because it checked every candidate against every small prime. The new one works the way the original Sieve of Eratosthenes does: each prime strikes out only its own multiples, so it can use every prime up to a billion (about 51 million of them) at almost no cost. More of the bad candidates are removed before any testing is done, so each test is more likely to find a prime. It leaves exactly the same primes as before; none is lost."));
    out.push(...table(["Size of primes", "Before, primes a second", "With the deep sieve, primes a second", "Times faster"],
      DEEP.rows.map((r) => [`${fmt(r.digits)} digits`, fmt(r.old_primes_per_second), fmt(r.deep_primes_per_second), r.ratio.toFixed(2)]), [1, 1.4, 1.6, 0.8]));
    out.push(...figure("sievegain", fig("fig_sievegain.png"), 480, "Primes found for every 1,000 tests, with the old sieve and with the deep one. The deeper the sieve, the fewer tests are wasted."));
  }
  if (KARA) {
    out.push(p("**A faster way to multiply big numbers.** The ordinary way of squaring a number takes four times as long when the number is twice as long. A trick found by Karatsuba in 1960 splits the number in two and gets the answer from three half-size squarings instead of four, and the trick can be repeated on each half. The answers are identical to before; only the time changes."));
    out.push(...table(["Size of numbers", "Before, tests a second", "With Karatsuba, tests a second", "Times faster"],
      KARA.rows.map((r) => [`${fmt(r.digits)} digits`, fmt(r.old_tests_per_second, 1), fmt(r.kara_tests_per_second, 1), r.ratio.toFixed(2)]), [1, 1.3, 1.5, 0.8]));
  }
  if (KFIND) {
    out.push(p(`**Both together.** With the deep sieve and Karatsuba the program found ${KFIND.primes} probable primes of 10,019 digits in ${fmt(KFIND.seconds)} seconds, one every ${fmt(KFIND.seconds_per_prime)} seconds. In round 16 it was one every 158 seconds.`));
  }
  return out;
};
const nPass = REG.filter((r) => r[2] === "Pass").length, nFail = REG.filter((r) => r[2] === "Fail").length;
const nPart = REG.length - nPass - nFail;
// ---------- an auditable tally of the tests (TEST_TALLY.md, at the top of the project) ----------
// The register above holds every test that had a pass mark and was run. TESTS.md also numbers a few items that are not pass-or-fail;
// they are listed here with the reason, so that the two counts can be reconciled by hand.
const NOT_COUNTED = [
  ["4C", "a measurement with no pass mark (no size limit, not like-for-like)"],
  ["6D", "a contrast case with a prediction and no pass mark"],
  ["11C", "a measurement with no pass mark"],
  ["15D", "a stretch question with a prediction and no pass mark"],
  ["20C", "a report of rates with no pass mark"],
  ["22B", "a report of a rate with a prediction and no pass mark"],
  ["23B", "a report of rates with no pass mark"],
  ["23D", "a stretch goal, written as not pass-or-fail"],
  ["26C", "a report, written as not pass-or-fail"],
  ["30C", "a measurement with no pass mark"],
  ["34C", "not attempted (it would have taken days)"],
  ["38D", "a measurement with no pass mark"],
  ["60B", "a measurement with no pass mark (one test on one thread, established programs)"],
  ["61K", "a measurement with no pass mark (the room the coefficients leave)"],
  ["62D", "a probe; its pass mark was for a rebuild that the remedy 62D′ made unnecessary"],
];
const writeTally = () => {
  const lines = ["# Tally of the tests", "",
    "Made by `report/build_report.js` from the result files, at the same time as the two documents. It lists every test that had a pass mark and was run, with its verdict. The pass marks themselves, written before each run, and the full results are in `TESTS.md` under the same numbers.", "",
    `**${REG.length} tests: ${nPass} passed, ${nFail} failed.**`, "",
    "How to read the count:", "",
    "- A test that was run again under a new, separately registered pass mark has its own row, marked with a prime (35A′, 42B′, 51D′ and so on). The first run keeps its own verdict.",
    "- 36D has four rows (one for each size at which it was run) and 45E has two (two angles).",
    "- A test whose result missed the letter of its pass mark is counted as failed, even where the thing tested turned out to hold; `TESTS.md` says so in each case.",
    "- \"Written before the run\" means written into `TESTS.md` before the program was run, usually minutes or hours before, by the same person and AI assistant who then ran it. Nobody independent registered or witnessed the pass marks.",
    "- Tests whose runs had not finished when this file was made are not in the list.", "",
    "| Test | Question | Verdict | Outcome |", "|---|---|---|---|",
    ...REG.map((r) => `| ${r[0]} | ${String(r[1]).replace(/\|/g, "/")} | ${r[2]} | ${String(r[3]).replace(/\|/g, "/")} |`), "",
    "## Numbered in TESTS.md but not counted", "",
    "| Item | Why it is not in the count |", "|---|---|",
    ...NOT_COUNTED.map((r) => `| ${r[0]} | ${r[1]} |`), ""];
  const file = path.join(__dirname, "..", "TEST_TALLY.md");
  fs.writeFileSync(file, lines.join("\n"), "utf8");
  console.log(`wrote ${file}`);
};


// roof formula at 1,002 digits: sentences that depend on whether the run has finished
const roofClean = T && T["22A"].mismatches === 0 && !(T["22A"].sieved_mismatches > 0);
const roofPlain = T
  ? `At 1,002 digits the same program produces about ${fmt(T["22B"].primes_per_second)} primes a second (${fmt(T["22B"].tests_per_second)} tests a second). `
    + (roofClean ? "The graphics card's verdict matched an independent calculation on every candidate checked" : "The graphics card's verdict did NOT match an independent calculation on every candidate checked")
    + `, and ${T["22A"].proved} of ${T["22A"].proof_attempts} sampled primes were then fully proven prime by a separate program (PARI).`
  : "A run at 1,002 digits had not finished when this draft was built.";
const c309 = T ? (T["22C"].find((r) => r.digits > 300 && r.digits < 320) || T["22C"][1]) : null;
const c1002 = T ? T["22C"].find((r) => r.digits > 1000) : null;
const first = T ? T["22B"].first_run_row_method : null;
const shortcutPlain = !T ? "" : ` A further arithmetic shortcut was tried in the latest round. It failed the test we had set for it: at 309 digits it is slower (${c309.ratio.toFixed(2)} times the speed).`
  + (c1002 ? ` But at 1,002 digits it is ${c1002.ratio.toFixed(1)} times faster, so the program now switches to it for numbers above about 690 digits, and sends the card bigger batches.` : "")
  + (first ? ` Before both changes the 1,002-digit rate was ${fmt(first.primes_per_second)} primes a second.` : "");
const largest = T ? BigInt(T.largest_example) : null;

// ====================================================================================================
// PART 1
// ====================================================================================================
const part1 = [
  h1("The project in plain terms", { newPage: true }),

  h2("The short version"),
  p("This project set out to find prime numbers faster on an ordinary home computer, and to come up with formulas of our own for doing it. This report covers everything done so far: forty-two rounds of experiments, all run on one PC with one graphics card. It is a working draft and will change as the work goes on."),
  ...bullets([
    "**A formula of our own that is richer in primes than any we could find in print.** We call it the woven formula. As a kind of polynomial it turned out to be known already (see below); using it for richness is our part. Its values are up to 15.8 times as likely to be prime as ordinary numbers of the same size. At 111 digits about 1 of its values in 16 is prime. An ordinary number of that size is prime about 1 time in 255.",
    "**A formula of our own that is faster than the best method we had before.** We call it the roof formula. On one home graphics card it produced about 7.9 million primes of 78 digits a second and about 34,700 primes of 309 digits a second, 1.5 to 2.1 times the rate of our previous fastest method on the same card. "
      + (DATA.deep ? `With the deeper sieve added in round 17 those figures are now ${(DATA.deep.rows[0].deep_primes_per_second / 1e6).toFixed(1)} million and ${fmt(DATA.deep.rows[2].deep_primes_per_second)}. ` : "") + roofPlain,
    "**A search engine and a primality test written for the graphics card.** The search covers candidate formulas about 240 million times faster than our first version. The test checks hundreds of thousands to hundreds of millions of numbers a second, depending on their size.",
    "**A negative result that shaped everything else.** A prime-rich formula does the same job as crossing out multiples of small primes (the sieve). Once both are used, no formula we tried makes a candidate more likely to be prime than any other. Speed has to come from cheaper arithmetic or faster hardware. Ours came from both.",
    "**What is not done.** Most of the primes from the speed runs are \"probable primes\": they passed a strong check but were not individually proven" + (DATA.proven_big ? " (the exceptions are the proven primes of rounds 20 and 21" + (ECPP ? ", and one roof prime of " + fmt(ECPP.proved[ECPP.proved.length - 1].digits) + " digits proven in round 25" : "") + (S4 ? ", and " + S4.proven + " spiral-formula primes of about 24,000 digits proven in round 30" : "") + ", described below)" : "") + ". " + (BACHP ? "Our record-level 2D value is known only as a narrow range, and only on a standard unproven assumption" : "One of our record-level values is still being verified") + ". The method needed for much larger primes (hundreds of thousands of digits) has only been started.",
  ]),
  note("**How to read the numbers.** \"Richness\" is used throughout. A richness of 10 means a formula's values are 10 times as likely to be prime as ordinary whole numbers of the same size."),

  h3("Our three formulas"),
  ...table(["Name", "The formula", "What it is best at", "Key number"], [
    ["2D formula", "n² + n + A, with A a carefully chosen whole number. Our best checked one: A = 7,973,353,767,905,339,111", "Making primes of any exact size you ask for", "Richness 10.88 (verified)" + (BACHP ? `; ${lo69} to ${hi69} for our 69-digit one` : "")],
    ["Woven formula (ours)", "Several 2D formulas woven into one longer formula. With two: n⁴ + 4n³ + " + Number(EXP.quartic_gpu[2]).toLocaleString("en-GB") + "n² + … (the full formula is in the paper)", "The highest chance that any one value is prime", "Richness 15.77 with four woven together"],
    ["Roof formula (ours)", "N = 2^{b} − (n² + n + A): a 2D formula hung just under a power of two", "Speed. Each test costs less", DATA.deep ? fmt(DATA.deep.rows[2].deep_primes_per_second) + " primes of 309 digits a second" : "34,703 primes of 309 digits a second"],
  ], [0.9, 2.2, 1.3, 1.2]),
  p("In each formula n simply counts 1, 2, 3, … and every n gives one candidate number. A sieve then throws out the candidates that a small prime divides, and the graphics card tests the rest."),
  ...figure("progress", fig("fig_progress.png"), 540, "How the speed has grown during the project, for primes of about 300 digits. Each bar is about 1.4 to 1,500 times the one above it; the big jump is the move to the graphics card."),

  h2("Primes, and why finding them is slow"),
  p("A prime is a whole number above 1 that only 1 and itself divide: 2, 3, 5, 7, 11, 13 and so on. There are infinitely many, but they thin out as numbers grow. Among numbers with 100 digits about 1 in 230 is prime. With 300 digits it is about 1 in 690, and with 1,000 digits about 1 in 2,300."),
  p("No practical formula is known that produces only primes. What everyone does is pick candidates and test each one. The test is a long calculation, and it slows down quickly as numbers grow: doubling the number of digits makes each test several times slower."),
  p("So there are two ways to find primes faster:"),
  ...bullets([
    "**Pick better candidates**, so fewer tests are wasted.",
    "**Make each test cheaper, or run more tests at once.**",
  ]),
  p("This project tried both. The first turned out to have a ceiling. The second is where the speed came from."),

  h2("How we worked"),
  p("Three rules were agreed at the start and kept throughout."),
  ...bullets([
    "Before each experiment, the pass mark was written down in a file (`TESTS.md`) and not changed afterwards.",
    "A pattern found on one set of numbers was checked on a second set that played no part in finding it.",
    "A method only counts if it beats the ordinary way of doing the same job. A failed test is reported as failed.",
  ]),
  p(`Of the ${REG.length} pass-or-fail tests recorded so far, ${nPass} passed and ${nFail} failed${nPart ? ` (${nPart} passed in part)` : ""}. Several of the failures were the most useful results. The full list is in the companion paper (Appendix C).`),

  h2("Better candidates: formulas that dodge small primes"),
  p("Most numbers are not prime because some small prime divides them. Half of all numbers are divisible by 2, a third by 3, a fifth by 5. The oldest trick, the **Sieve of Eratosthenes**, crosses those out before any testing is done."),
  p("Here is a sieve done by hand on a small formula, n² + n + 11, for n from 0 to 39. This formula can never be divided by " + EXP.sieve_dodged.slice(0, 4).join(", ") + ", so those primes need no attention. The prime 11 divides the value whenever n is 0 or 10, and then again every 11 steps: 11, 21, 22, 32, 33. The prime 13 does the same from 1 and 11, and so on. Each prime walks along the row and strikes out its own victims (Figure " + fn("sievedemo") + "). Of the 40 values, " + EXP.sieve_struck + " are struck out and " + EXP.sieve_survivors.length + " are left. In this small case every one of the survivors is prime. With big numbers the sieve cannot finish the job, so the survivors go on to the full test, but far fewer tests are wasted."),
  ...figure("sievedemo", fig("fig_sievedemo.png"), 540, "A sieve by hand. Orange: values struck out by each prime. Green: what is left to test."),
  p("Some formulas do part of that work by themselves. Euler noticed in 1772 that n² + n + 41 gives a prime for every n from 0 to 39. The reason is that no prime below 41 can ever divide a value of this formula. It dodges all of them. If the whole numbers are written in a spiral, formulas like this show up as straight lines crowded with primes (Figure " + fn("ulam") + ")."),
  ...figure("ulam", res("ulam_spiral.png"), 400, "The whole numbers from 1 to 491,401 written in a spiral. Dark dots are primes. The two coloured lines are the formulas n² + n + 41 and n² + n + 17."),
  p("We measure a formula by its **richness**: how many times as likely its values are to be prime as ordinary numbers of the same size. Euler's formula has richness 6.64. The highest value published for a formula of this kind is 11.31, for a constant of about 70 digits, found in 2003 by Jacobson and Williams with a purpose-built sieving machine."),

  h3("Searching on the graphics card"),
  p("Finding a rich formula is a pattern-matching job. For each small prime, some values of the constant A dodge it and some do not, and we want a constant that dodges as many as possible. We wrote a search for the graphics card (GPU) that only ever visits constants that already dodge the first group of primes, and checks 64 candidates at a time against the next group. It covered every constant up to about 33 billion billion in five and a half minutes."),
  ...bullets([
    "It rediscovered the published record formulas of 1990 and 2003 by itself, with the same richness to five figures. This is the main evidence that the search and the scoring are right.",
    "It found n² + n + 7,973,353,767,905,339,111, with richness 10.88. We then verified that value by class numbers, the method used for published records. It is higher than the published values for constants of up to 30 digits, and lower than published values for constants of 40 digits and more.",
    "A second technique builds the constant so that the first primes are dodged automatically. Ten minutes of searching that way gave a 69-digit constant with richness 11.68, above the published record of 11.31. " + (BACHP
      ? `In round 19 we pinned this down with a published theorem, the one the record-holders themselves use. It says that the richness is certainly between ${lo69} and ${hi69}, provided a famous unproven assumption holds (the Extended Riemann Hypothesis). The published record relies on the same assumption. So on equal terms our formula beats it. Two cautions: the exact value needs a much longer calculation, which is still running, and nobody independent has checked our working yet.`
      : "That value has been calculated three ways that agree to four figures, and cross-checked by counting actual primes, but its formal verification is a very long calculation that has not finished. Until it does, we do not claim a record."),

  ]),

  h3("More dimensions"),
  p("The formula n² + n + A belongs to what mathematicians call a 2-dimensional number system. An early question in the project was what happens in 3, 4 or more dimensions. The nearest real mathematics is the degree of the formula: a formula with n³ in it is 3-dimensional, and so on. Certain special formulas of degree d dodge each prime about d − 1 times in d, against 1 time in 2 for the simple formula, so they should be able to dodge longer runs of small primes."),
  p("We tested one known family of formulas for each dimension with the same amount of searching, ten million candidates each (Figure " + fn("ladder") + ")."),
  ...figure("ladder", fig("fig_ladder.png"), 560, "Best richness found for each family of formulas, with the same search effort for each. Grey bars are families that can never dodge one particular small prime."),
  p("Richness climbed from 8.3 in 2D to 11.5 in 5D. Two families came out far lower, for a clear reason: every formula in the 4D Gras family is stuck being divisible by 2 half the time, and every formula in the 6D Gras family is stuck on 3. A 6D shape that we built ourselves to avoid that problem reached 11.57."),
  p("So the project's working hypothesis became: **richness rises with dimension, provided the shape is free to dodge every small prime.** With that condition it held at every step tested, from 2D to 6D."),

  h3("Our own formula: the woven formula"),
  p("The families above were found by other people. The woven formula was built here, from the simplest shape there is, n² + n + A, used several times over. An outside reviewer later pointed out that, as a kind of polynomial, it was already known (mathematicians call such polynomials generalised Swinnerton-Dyer polynomials) and our searches had missed the name; what is ours is using it to get high richness, the search for its constants, and the examples."),
  p("Think of each copy as a thread. One thread blocks about half of the small primes: those primes can never divide its values. Weave several threads into one formula and a prime can only get through if it gets past every thread. The constants are chosen one at a time. The second is picked to block the primes the first lets through, the third to block what both miss, and so on (Figure " + fn("gaps") + ")."),
  ...figure("gaps", fig("fig_gaps.png"), 520, `How the gaps close for our three-shape formula. Of the ${DATA.gaps.odd_primes_below_1789} odd primes below 1,789, ${DATA.gaps.past_1} get past one shape, ${DATA.gaps.past_1_2} get past two, and none gets past all three.`),
  p("With three shapes woven together, no prime below 1,789 can divide any value of the formula. With four, no prime below 4,507 can. The price is that the numbers get bigger: weaving two shapes gives a formula with n⁴ in it, three give n⁸, four give n¹⁶."),
  p("A small example. Take Euler's n² + n + 41. The first primes that can divide its values are " + EXP.toy_get_past.first.slice(0, 4).join(", ") + ". Weave it with n² + n + " + EXP.toy_a2 + ", which blocks all of those. The woven formula is n⁴ + " + EXP.toy_woven[1] + "n³ + " + Number(EXP.toy_woven[2]).toLocaleString("en-GB") + "n² + " + Number(EXP.toy_woven[3]).toLocaleString("en-GB") + "n + " + Number(EXP.toy_woven[4]).toLocaleString("en-GB") + ", and now no prime below " + EXP.toy_first_roots[0] + " can divide any of its values. Of its first 100 values, " + EXP.toy_prime_count_100 + " are prime."),
  ...table(["Shapes woven", "Size of its numbers", "Richness", "What that means"], [
    ["2", "14 to 18 digits", "11.31", "73,695 of its first 300,000 values are prime"],
    ["2, constant chosen by GPU", "27 digits", "12.27", "No prime below 643 can divide a value"],
    ["3", "57 digits", "13.96", "No prime below 1,789 can divide a value"],
    ["3, larger search", "68 digits", "14.15", "No prime below 1,439 can divide a value"],
    ["4", "111 digits", "15.77", "18,646 of its first 300,000 values are prime: about 1 in 16"],
  ], [20, 17, 10, 40]),
  ...figure("woven", fig("fig_woven.png"), 480, "Richness of the woven formula as shapes are added, with the constants chosen by a small search on the processor and by a large search on the graphics card."),
  p("All five values have been confirmed by class numbers, a separate method that shares nothing with the search. A full picture of how the weaving works is at the back of this report (Picture A)."),
  ...figure("size", fig("fig_size.png"), 560, "Richness against the size of the numbers a formula produces. Bigger numbers make high richness easier to reach, so the fair comparison is between formulas of similar size."),
  ...figure("published", fig("fig_published.png"), 500, "Our best richness at each degree against the best published value that two literature searches could find."),
  p("How to read Figure " + fn("published") + " honestly. At degree 3 and above, nobody seems to have tried hard: the published figures there were by-products of other work. Being ahead there means being first to try, which is different from beating a field of competitors. At degree 2, where people have tried for decades, we are ahead only with a value that is still being verified."),
  p("One caution a specialist would raise at once: richness says how likely a single value is to be prime. A high-degree formula's values grow very quickly, so it has far fewer values of any one size than a simple formula has. The woven formula is rich, but it is not a bigger supply of primes."),

  h2("The catch: richness and the sieve are the same thing"),
  p("Does a richer formula find primes faster? We tested this directly, more than once, and the answer is no."),
  p("Take any list of candidates and cross out everything divisible by a prime below 100,000. What is left has richness of about 20, whether the list began as plain odd numbers (richness 1.9) or as our richest formula (15.8). Figure " + fn("sieve") + " shows all six lists arriving at the same place."),
  ...figure("sieve", fig("fig_sieve.png"), 560, "Richness of the candidates that reach the primality test, as the sieve goes deeper. Every formula ends up between 19 and 21."),
  p("A rich formula has done part of the sieving in advance, for free. That is worth something: the sieve has less to do. But the formula cannot lift its candidates above the level the sieve reaches anyway, and the sieve is cheap. In a straight race on the same computer with the same test, \"rich formula plus sieve\" and \"plain numbers plus sieve\" finished level, within 10% either way, at every size from 19 to 300 digits."),
  p("This is the main negative result of the project, and it redirected the work. Richness is worth having for its own sake, and may interest mathematicians. **Speed has to come from somewhere else.**"),

  h2("Faster tests: the graphics card and the roof formula"),
  h3("The test on the graphics card"),
  p("A graphics card can run many thousands of small calculations at the same moment. We wrote our own big-number primality test for it, so candidates are sieved and tested without ever leaving the card."),
  ...table(["Size of primes", "Graphics card, primes a second", "One processor core, primes a second"], [
    ["19 digits", "131 million", "64,256"],
    ["100 digits", "1.78 million", "725"],
    ["300 digits", "24,433", "17"],
  ], [1, 1.4, 1.4]),
  p("The comparison column needs a warning. It is a single processor core running Python, which is slow. " + (DATA.race && DATA.race.rows.length >= 3
    ? "So in round 18 we ran a fair race: the same test with GMP, the standard fast big-number library, on all 12 processor threads, on exactly the same candidates. The graphics card was " + DATA.race.rows.slice(0, 3).map((r) => Math.round(r.ratio) + " times faster at " + fmt(r.digits) + " digits").join(", ") + (DATA.race.rows[3] ? ", and " + DATA.race.rows[3].ratio.toFixed(0) + " times at " + fmt(DATA.race.rows[3].digits) : "") + ". The two never disagreed about whether a number was prime. "
    : "Against a well-written program using all 12 processor threads, we estimate the card is about 45 to 80 times faster. ") + "Either way this gain comes from hardware and programming, not from mathematics: every prime still needs a full test."),

  h3("Our second formula: the roof formula"),
  p("After sieving, all formulas give equally good candidates. So a faster formula has to make each test cheaper. The roof formula does that by placing its numbers just below a power of two:"),
  mono("N = 2^b − (n² + n + A)", 22),
  p("A small example of why this is cheap. Take the number 2^{16} − 15 = 65,521. To find the remainder of a big number on division by 65,521, a computer normally has to do a long division. But because 65,521 sits just under 65,536 (which is 2^{16}), there is a shortcut: cut the big number into a top part and a bottom part, multiply the top part by 15, and add the bottom part. For " + fmt(EXP.fold.square) + " that gives " + fmt(EXP.fold.H) + " × 15 + " + fmt(EXP.fold.L) + " = " + fmt(EXP.fold.after1) + ", and doing it once more gives " + fmt(EXP.fold.after2) + ", the right answer, with no division at all. The roof formula's numbers are built so that this shortcut always works."),
  p("Computers work in binary, where a power of two is a 1 followed by zeros. A number just beneath it is a long run of 1s with a small disturbance at the end. For numbers of that shape, the slowest step of the test (finding a remainder, thousands of times over) almost disappears. The formula part still dodges the smallest primes, up to 43. Picture B at the back shows this in detail."),
  ...figure("speed", fig("fig_speed.png"), 560, "Primes found per second against their size. Both axes are stretched (logarithmic) so the three lines can share one picture."),
  ...table(["Size of primes", "Roof formula, primes a second", "Previous fastest (2D formula on the same card)", "Times faster"],
    DATA.speed_roof.map((r) => [`${r.digits} digits`, fmt(r.roof), fmt(r.twod), r.ratio.toFixed(2)]), [1, 1.4, 1.8, 0.8]),
  p("The roof formula is the fastest method we have at every size tested. " + (T ? roofPlain + " " : "") + "Its limits: all of its primes sit just below a power of two, and its sizes come in steps of about 9.6 digits." + shortcutPlain),

  ...round16Plain(),
  ...round17Plain(),
  ...round20Plain(),
  ...round23Plain(),
  ...round24Plain(),
  ...round25Plain(),
  ...round26Plain(),
  ...round27Plain(),
  ...round28Plain(),
  ...round29Plain(),
  ...deepSearchPlain(),
  ...round30Plain(),
  ...round30bPlain(),
  ...round31Plain(),
  ...round32Plain(),
  ...widePlain(),
  ...spacePlain(),
  ...stepPlain(),
  ...laterPlain(),
  ...piPlain(),

  h2("Other ideas we tested"),
  ...table(["Idea", "What we found"], [
    ["Rich rows of the \"Riesel plane\" (numbers k·2^{n} − 1 laid out in a grid)", "Some rows hold 7.5 times as many primes as others, and which ones can be predicted. But a test in a rich row is no more likely to succeed: 16.0 primes per thousand tests against 16.2 on average. Rich rows just have more candidates."],
    ["The prime walk (a line that turns at every prime)", "The walk is far more evenly balanced between left and right turns than coin flips would make it (Figure " + fn("walk") + "). That is a real and known pattern. It cannot be used to predict anything: betting on it was right 49.996% of the time."],
    ["Clusters of primes (constellations)", "The graphics card finds 2,112 clusters of six 31-digit primes a second, about 200 times our own CPU sieve. A record attempt on longer clusters would need days of running and has not been started."],
    ["The \"imaginary mirror\" method", "It worked, and gives fully proven primes at about the speed of our 2D method. It turned out to be the classical Lucas–Lehmer–Riesel test used for record primes, so it was dropped as not ours. The code is kept."],
    ["3D, 4D and 5D formulas for speed", "On the graphics card 3D ties 2D, 4D is 13% faster and 5D is 13% slower."],
  ], [1, 2.2]),
  ...figure("walk", res("prime_walk.png"), 580, "The prime walk. Left: the real primes below ten million. Right: the same primes with each turn decided by a coin flip."),

  h2("What is ours, and how sure we are"),
  ...table(["Result", "Where it stands"], [
    ["Woven formula: the construction, the one-constant-at-a-time search, the examples", "Built here, but as a kind of polynomial it is already known (generalised Swinnerton-Dyer polynomials); our two literature searches missed that. Its use to get high richness was not found in print, which is not proof that it is new. The richness values are confirmed by class numbers. Our own review judged it enough for a short note, not a research paper. No mathematician has reviewed it yet."],
    ["Roof formula", "Our combination of a prime-dodging formula with numbers just under a power of two. The cheap arithmetic for such numbers is standard in cryptography. A short search found each ingredient in print but not the combination; the search was shallow, so this is not proof that it is new."],
    ["2D formula with richness 10.88 (19-digit constant)", "Verified by class numbers. The highest value we know of for constants of up to 30 digits."],
    ["2D formula with richness 11.68 (69-digit constant)", BACHP ? `Its richness is guaranteed to lie between ${lo69} and ${hi69}, above the published record of 11.31, provided the Extended Riemann Hypothesis is true. The published record depends on the same assumption. The exact value is still being calculated, and nobody independent has checked our working.` : "Calculated and cross-checked. Not yet verified. Above the published 11.31."],
    ["Search engine, GPU primality test, the other tools", "Written here. The techniques inside them are published and are named in the companion paper."],
    ["Primes produced in the speed runs", "\"Probable primes\": each passed one strong test. Thousands were re-checked with a stronger test and none failed. They are not individually proven unless this report says so."],
  ], [1, 2.2]),

  h2("Running it yourself: the control panel"),
  p("The project now has a control panel. Double-click `Start control panel.bat` in the project folder and a page opens in your browser. Pick a method (the 2D formula, the roof formula, the proven shape, the spiral formula, the step-changing spiral or the prime maker), type the size you want in digits, and the page tells you roughly how long it will take and how many primes to expect before you start. While it runs you see the progress, the speed and each prime as it is found, labelled probable or proven, with graphs; a Stop button ends the run and keeps what it has found."),
  p("It runs only on your own computer and sends nothing anywhere. It uses the same programs as the rest of this report and changes none of them. Two honest limits: it has been tested on one graphics card only (an RTX 4070 with 12 GB; other NVIDIA cards should work but are untested), and the woven formula is not in it, because we have no program that produces primes from that formula on demand."),

  h2("Can you check this?"),
  p("This work was done at home, outside any university, and no expert has reviewed it. Everything needed to check it is public: the programs, every result file and the full test record. If you are a mathematician or a programmer, these are the checks that would help most."),
  ...bullets([
    "**The 69-digit formula.** The companion paper (its Section 10 and Appendix G) sets out the theorem we used and the exact formulas. A separate 40-line program, `verify_bach.gp`, repeats the calculation in about a minute on any computer without a graphics card.",
    "**The woven formula.** As a polynomial it is a known kind (Swinnerton-Dyer); has it been used before to get high richness? The paper lists the numbers needed to recompute its richness independently.",
    "**The roof formula.** Has anyone used this trick before?",
    "**The primes themselves.** The lists of primes are in the result files and can be tested with any prime-testing program. The proven ones need only one calculation each to re-check.",
  ]),
  p("A report that something is wrong is as welcome as a confirmation. Problems can be reported on the project's GitHub page, https://github.com/Neon-Sparks/prime-rich-polynomials."),

  h2("What comes next"),
  ...bullets([
    "**Bigger primes.** The roof formula now runs at 30,000 digits with the transform squaring and a sieve to a trillion. A proven prime of 100,000 digits is within reach but has not been attempted.",
    "**The spiral formula on the graphics card.** Build its arithmetic and a sieve for a two-counter formula, and measure whether it is really faster. Ask the authors of the 2016 paper whether the formula is known.",
    "**One formula that is both rich and cheap to test.** An idea only, so far.",
    "**The 69-digit formula.** Have the new result checked by someone independent, and let the exact calculation keep running.",
    "**Have the woven formula checked by a mathematician**, and search for earlier work on the roof formula.",
    "**One new idea each round**, tested the same way as the others.",
  ]),

  h2("Words used in this report"),
  ...table(["Word", "Meaning"], [
    ["Prime", "A whole number above 1 that only 1 and itself divide."],
    ["Candidate", "A number we are about to test."],
    ["Primality test", "The calculation that decides whether a candidate is prime."],
    ["Probable prime", "A number that has passed a strong test which composite numbers almost never pass. Not a proof."],
    ["Proven prime", "A number for which a full proof of primality has been computed."],
    ["Sieve", "Crossing out multiples of small primes before testing."],
    ["Dodging a prime", "A formula dodges a prime when that prime can never divide any of its values."],
    ["Richness", "How many times as likely a formula's values are to be prime as ordinary numbers of the same size."],
    ["Degree, dimension", "The highest power of n in a formula. In this report \"3D\" means degree 3, and so on."],
    ["GPU", "The graphics card. It runs thousands of small calculations at once."],
    ["Class number, certified", "A class number is a quantity from number theory that fixes a formula's richness exactly. \"Certified\" or \"confirmed by class numbers\" means the richness was worked out that way, as published records are."],
  ], [1, 3]),
];

// ---------- picture gallery (sideways pages) ----------
function wideFigure(file, letter, caption, maxH = 500) {
  const data = fs.readFileSync(file);
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  let width = 925, height = Math.round((width * h) / w);
  if (height > maxH) { height = maxH; width = Math.round((height * w) / h); }
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 60 },
      children: [new ImageRun({ type: "png", data, transformation: { width, height }, altText: { title: `Picture ${letter}`, description: caption, name: `picture${letter}` } })],
    }),
    new Paragraph({ alignment: AlignmentType.CENTER, children: runs(`**Picture ${letter}.** ${caption}`, { size: 18, color: INK2 }) }),
  ];
}
const gallery = [
  h1("Pictures"),
  p("These three pictures were made during the project. They are also in the `results` folder at full size."),
  ...wideFigure(res("woven_method.png"), "A", "How the woven formula works, for the three-shape formula with 57-digit numbers.", 420),
  new Paragraph({ children: [new PageBreak()] }),
  ...wideFigure(res("roof_method.png"), "B", "How the roof formula works. The constant shown is an example built by the same rule as the program's."),
  new Paragraph({ children: [new PageBreak()] }),
  ...wideFigure(res("riesel_plane_sorted.png"), "C", "The Riesel plane (numbers k·2^n − 1), rows sorted by their pattern score. Rich rows hold more primes, but no more per test."),
];

// ---------- front matter ----------
const front = [
  new Paragraph({ spacing: { before: 2400, after: 200 }, children: [new TextRun({ text: "Finding primes with patterns and a graphics card", bold: true, size: 56, color: INK })] }),
  new Paragraph({ spacing: { after: 600 }, children: [new TextRun({ text: "A plain-language summary of the project", size: 30, color: INK2 })] }),
  new Paragraph({ spacing: { after: 120 }, children: [new TextRun({ text: "Malcolm Christopher", size: 26 })] }),
  new Paragraph({ spacing: { after: 120 }, children: [new TextRun({ text: "Working draft, 1 December 2026", size: 24 })] }),
  new Paragraph({ spacing: { after: 600 }, children: [new TextRun({ text: "Covers rounds 1 to 42 of the project. Figures and text will change as the work continues.", size: 22, color: INK2 })] }),
  note("This summary is written for anyone and needs no mathematics. The definitions, exact formulas, proofs, data and the commands needed to repeat every result are in the companion paper, `Prime_project_paper.docx`. Graphs are drawn from the project's saved result files. Everything is public at https://github.com/Neon-Sparks/prime-rich-polynomials."),
  new Paragraph({ pageBreakBefore: true, spacing: { after: 200 }, children: [new TextRun({ text: "Contents", bold: true, size: 34 })] }),
];
const contents = toc.map((t) => new Paragraph({
  spacing: { before: t.level === 1 ? 200 : 0, after: 50 }, indent: { left: t.level === 1 ? 0 : 360 },
  children: [new InternalHyperlink({ anchor: t.id, children: [new TextRun({ text: t.text, bold: t.level === 1, color: t.level === 1 ? INK : "1C5CAB", size: t.level === 1 ? 24 : 21 })] })],
}));

// ---------- document ----------
const headStyle = (size, before, after) => ({
  run: { font: FONT, size, bold: true, color: INK }, paragraph: { spacing: { before, after }, keepNext: true },
});
const footer = () => new Footer({ children: [new Paragraph({
  alignment: AlignmentType.CENTER,
  children: [new TextRun({ children: ["Page ", PageNumber.CURRENT], size: 18, color: INK2 })],
})] });
const header = () => new Header({ children: [new Paragraph({
  alignment: AlignmentType.RIGHT,
  children: [new TextRun({ text: "Finding primes with patterns and a graphics card · plain-language summary · draft, 1 December 2026", size: 16, color: "898781" })],
})] });
const margin = { top: 1440, bottom: 1440, left: 1440, right: 1440 };

const doc = new Document({
  creator: "Malcolm Christopher", title: "Finding primes with patterns and a graphics card",
  description: "Plain-language summary of the project, working draft of 1 December 2026",
  styles: {
    default: {
      document: { run: { font: FONT, size: 22, color: INK } },
      heading1: headStyle(38, 0, 240),
      heading2: headStyle(28, 400, 160),
      heading3: headStyle(23, 260, 100),
    },
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 260 } } } }] },
      { reference: "steps", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 340 } } } }] },
    ],
  },
  sections: [
    { properties: { page: { size: { width: 11906, height: 16838 }, margin } }, headers: { default: header() }, footers: { default: footer() },
      children: [...front, ...contents, ...part1] },
    { properties: { page: { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE }, margin } }, headers: { default: header() }, footers: { default: footer() },
      children: gallery },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(HERE, "Prime_project_plain_summary.docx");
  fs.writeFileSync(out, buf);
  writeTally();
  console.log(`wrote ${out} (${(buf.length / 1e6).toFixed(1)} MB), ${figN} figures, ${REG.length} tests: ${nPass} pass, ${nFail} fail, ${nPart} part`);
});

module.exports = { FULL10K, DUEL, TT, MCL, ST2, SPR, ttStrings, ttDiffer, WSP, W53E, W53EP, SS1, SS2, SS3, TRI, STEP, STP, STS, GST, PIP, PAT, WAV, S49E, S49EP, S2, S2WRONG, REG, DATA, T, PV, BIG, DEEP, KARA, KFIND, PB, P30, PRATE, TUNE, TGAIN, tuneRow, TR, PSV, trStage, trWorth, trSecs, NTT, nttRate, nttHours, ECPP, N10K, C10K, RN, RN_RATE, RN_SIEVE, RN_PREP, RN30, RN30_OK, SP, WHL, NBR, SG, S4, S4P, SPF, SIX, S8, S8F, S8P, SGRATE, ROOF24, fmt };
