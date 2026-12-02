// Builds the mathematics paper as a Word file.
//   node build_paper.js      (run "python make_figures.py" first; both from the report folder)
// It also runs build_report.js, which writes the plain-language summary and supplies the shared data.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType,
  BorderStyle, AlignmentType, ImageRun, LevelFormat, Footer, PageNumber, VerticalAlign,
  Math: OMath, MathRun, MathFraction, MathSuperScript, MathSubScript, MathSubSuperScript, MathRadical,
} = require("docx");
const { S2, S2WRONG, REG, DATA, T, PV, BIG, DEEP, KARA, KFIND, PB, P30, PRATE, TUNE, TGAIN, tuneRow, TR, PSV, trStage, trWorth, trSecs, NTT, nttRate, nttHours, ECPP, N10K, RN, RN_RATE, RN_SIEVE, RN_PREP, RN30, RN30_OK, SP, SG, S4, S4P, SPF, SIX, S8, S8F, S8P, SGRATE, ROOF24, fmt } = require("./build_report.js");
const NB = DATA.neighbour || null, WH = DATA.wheel || null;
const NBOK = NB && NB["38A"] && NB["38B"] && NB["38C"] && NB["38D"];
const NB_GRIDS = [["square (x^2 + y^2)", "x² + y²"], ["triangular (x^2 + xy + y^2)", "x² + xy + y²"], ["x^2 + 2y^2", "x² + 2y²"], ["x^2 + xy + 2y^2", "x² + xy + 2y²"],
  ["x^2 + xy + 3y^2", "x² + xy + 3y²"], ["x^2 + xy + 5y^2", "x² + xy + 5y²"], ["x^2 + xy + 11y^2", "x² + xy + 11y²"], ["x^2 + xy + 17y^2", "x² + xy + 17y²"], ["x^2 + xy + 41y^2", "x² + xy + 41y²"]];
const andList = (a) => (a.length > 1 ? a.slice(0, -1).join(", ") + " and " + a[a.length - 1] : a[0]);
const ROOF30_FIG = RN30_OK.length > 0 && fs.existsSync(path.join(__dirname, "figures", "fig_roof30k.png"));
const SPM = DATA.spiral_map || null;
const RACE = DATA.race && "27B" in DATA.race ? DATA.race : null;
const REPEAT = DATA.repeat || null;
const BACH = DATA.bach && "28B" in DATA.bach ? DATA.bach : null;
const b69 = BACH ? BACH.a69 : null;
const erh69 = b69 ? `${b69.C_low.toFixed(4)} < C < ${b69.C_high.toFixed(4)}` : "";

const HERE = __dirname;
const FIG = path.join(HERE, "figures");
const CONTENT = 9026;
const INK = "000000", INK2 = "444444", RULE = "999999";
const FONT = "Cambria", MONO = "Consolas";

// ---------- text helpers ----------
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|__[^_]+__|`[^`]+`|\^\{[^}]+\}|_\{[^}]+\})/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(...runs(t.slice(2, -2), { ...base, bold: true }));
    else if (t.startsWith("__")) out.push(...runs(t.slice(2, -2), { ...base, italics: true }));
    else if (t.startsWith("`")) out.push(new TextRun({ text: t.slice(1, -1), ...base, font: MONO, size: (base.size || 22) - 3 }));
    else if (t.startsWith("^{")) out.push(new TextRun({ text: t.slice(2, -1), ...base, superScript: true }));
    else out.push(new TextRun({ text: t.slice(2, -1), ...base, subScript: true }));
    last = re.lastIndex;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}
const p = (text, o = {}) => new Paragraph({
  children: runs(text, o.run || {}), alignment: AlignmentType.JUSTIFIED, spacing: { after: 130, line: 280 }, ...o.para,
});
const sec = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs(text) });
const sub = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs(text) });
const bullets = (items) => items.map((t) => new Paragraph({
  numbering: { reference: "bullets", level: 0 }, children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 70, line: 280 },
}));
let stepsInstance = 0;
function steps(items) {
  const instance = ++stepsInstance;
  return items.map((t) => new Paragraph({
    numbering: { reference: "steps", level: 0, instance }, children: runs(t), alignment: AlignmentType.JUSTIFIED, spacing: { after: 70, line: 280 },
  }));
}
// Definition, Proposition, Remark ... : bold label, italic statement
const thm = (label, text) => new Paragraph({
  children: [new TextRun({ text: label + ". ", bold: true }), ...runs(text, { italics: true })],
  alignment: AlignmentType.JUSTIFIED, spacing: { before: 120, after: 130, line: 280 },
});
const rem = (label, text) => new Paragraph({
  children: [new TextRun({ text: label + ". ", bold: true }), ...runs(text)],
  alignment: AlignmentType.JUSTIFIED, spacing: { before: 120, after: 130, line: 280 },
});
const proof = (text) => new Paragraph({
  children: [new TextRun({ text: "Proof. ", italics: true }), ...runs(text + " □")],
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 160, line: 280 },
});
// "In plain terms": what a section does, without formulas, for a reader who is not a mathematician
const plain = (text, topic) => new Paragraph({
  children: [new TextRun({ text: "In plain terms" + (topic ? " (" + topic + "). " : ". "), bold: true }), ...runs(text)],
  spacing: { before: 100, after: 160, line: 280 }, indent: { left: 160, right: 160 },
  shading: { type: ShadingType.CLEAR, fill: "F3F2EE" },
  border: { left: { style: BorderStyle.SINGLE, size: 12, color: "2A78D6", space: 6 } },
});
// a calculation on numbers small enough to check by hand
const worked = (text, topic) => rem("Worked calculation" + (topic ? " (" + topic + ")" : ""), text);
const mono = (text, size = 17) => new Paragraph({
  children: [new TextRun({ text, font: MONO, size })], spacing: { after: 100 }, indent: { left: 200 },
});
const code = (lines) => lines.map((t, i) => new Paragraph({
  children: [new TextRun({ text: t, font: MONO, size: 17 })], indent: { left: 200 }, spacing: { after: i === lines.length - 1 ? 160 : 0 },
}));

// ---------- numbering of equations, tables, figures and references ----------
const EORDER = ["bh", "c", "cd", "cert", "woven", "wovenL", "roof", "proth", ...(SP ? ["spiral"] : [])];
const TORDER = ["glance", "largest", "engine", "quad", "cert", ...(BACH ? ["bach"] : []), "jw", "woven", "lit", "sieve", "sievespeed",
  "factory", "roof", "sqr", "big", "fft", ...(DEEP ? ["deep"] : []), ...(KARA ? ["kara"] : []),
  ...(PV ? ["proth"] : []), ...(PV && PB && TUNE && TGAIN ? ["tune"] : []), ...(PV && PB && TR ? ["trillion"] : []), ...(PV && PB && NTT && TR ? ["ntt"] : []), ...(RN ? ["roofntt"] : []), ...(ECPP ? ["ecpp"] : []),
  ...(RACE ? ["race"] : []), ...(REPEAT ? ["repeat"] : []), ...(SP ? ["spiral"] : []), ...(NBOK ? ["neighbour"] : []), ...(SP && SG && SG.selftest && SG.sieve_4096 && S4 ? ["sixprimes"] : []), ...(SP && SG && SG.sieve_8192 ? ["spiralgpu"] : []),
  "families", "ladder", "sweeps", "poly", "tuples", "mirror"];
const FORDER = ["size", "sievedemo", "sieve", ...(DEEP ? ["sievegain"] : []), "speed", "progress",
  ...(PV && PB && TR ? ["deepshare", "deepgain"] : []), ...(WH && WH.count && WH.same_lists && DATA.wheel_figure ? ["wheel"] : []), ...(PV && PB && NTT && TR ? ["transform", "bigprime"] : []),
  ...(ROOF30_FIG ? ["roof30k"] : []), ...(ECPP ? ["ecpp"] : []), ...(SP && DATA.spiral_how ? ["spiral_how"] : []), ...(SP && SPM ? ["spiral"] : []),
  ...(SP && NBOK && DATA.neighbours ? ["neighbours"] : []), ...(SP && NBOK ? ["grids", "proof_curves"] : []), ...(SP && SG && SG.selftest && SG.sieve_4096 && S4 && DATA.spiral_hunt ? ["spiral_hunt"] : []),
  ...(SP && SPF && SPF.count && SPF.small && SIX && DATA.spiral_proofs ? ["spiral_proofs"] : []), ...(S2 && DATA.spiral_tuned_fig ? ["spiral_tuned"] : []), ...(SP && DATA.family_compare ? ["family_compare"] : []), "ladder"];
// a note placed under each figure's caption
const READ = {
  size: "Each point is one formula. The further right it lies, the larger the numbers it produces (the horizontal axis is logarithmic); the higher it lies, the richer it is. Points should be compared with others at about the same horizontal position. At about 70 digits our quadratic (11.68) lies above the published record (11.31), and each woven polynomial lies above every other formula of its size.",
  sievedemo: "Each column is one value of n and each row is one sieving prime. An orange square means that prime divides the value. The bottom row shows in green the values that no prime has struck.",
  sieve: "Each line follows one source of candidates as the sieve is made deeper, from left to right. At the left, with no sieve, the sources differ by a factor of eight (1.9 to 15.8). At the right they all lie between 19 and 21: the sieve has removed the advantage of the rich formulas.",
  sievegain: "Each pair of bars is one size of number. The taller the bar, the fewer tests are wasted on composite numbers. The bars fall from left to right because primes become rarer as numbers grow.",
  speed: "Both axes are logarithmic: each gridline stands for ten times the one below it, and a constant gap between two lines means a constant ratio. The gap between the two GPU lines is a factor of 1.5 to 2. The gap down to the processor line is a factor of 1,400 to 3,000.",
  progress: "Each bar is one stage of the project, for primes of about 300 digits. The axis is logarithmic, so equal lengths are equal ratios. From the first bar to the last the rate rises from " + fmt(DATA.progress[0].primes_per_second) + " to " + fmt(DATA.progress[DATA.progress.length - 1].primes_per_second) + " primes per second.",
  ladder: "Each bar is the best formula found in one family after the same amount of searching; longer is richer. The bars lengthen with the degree, except for the two grey families, which cannot avoid one particular small prime whatever the parameter.",
  deepshare: "The horizontal axis is the depth of the sieve, with the time needed to reach it written underneath. The height is the share of the candidates, already sieved to a billion, that the deeper sieve removes. The dots are measurements and the grey curve is the prediction. Each tenfold step takes ten times as long as the one before and removes less.",
  deepgain: "Each line is one size of number. A point above the horizontal line means more primes per hour than with the old sieve, the time of the deeper sieve included; a point below it means the deeper sieve is a loss. The larger the numbers, the deeper it pays to sieve, because each test saved is worth more.",
  transform: "Both axes are logarithmic. Each line gives complete tests per second for one squaring method at three sizes. Where the blue line is above the orange one the transform is the faster; the ratio is written under each size.",
  ecpp: ECPP ? "Both axes are logarithmic, so a straight line means that the time grows as a fixed power of the number of digits, and its slope is that power, here about " + ECPP.fit.exponent_all_points.toFixed(1) + ". The blue dots are measured proofs, each with a certificate that was checked. The open circle at 10,019 digits is where the fitted line arrives; no proof of that size was made." : "",
  spiral: SPM ? "Each blue dot is a point z = a + bi of the grid (1 ≤ a ≤ " + SPM.radius + ", 0 ≤ b ≤ " + SPM.radius + ", a ≡ b (mod 2)) for which N(z) with L = " + SPM.L + " is a probable prime: " + fmt(SPM.primes) + " of the " + fmt(SPM.grid_points) + " points. The orange dots on the bottom edge (b = 0) are the one-variable shape a^{" + 2 * SPM.L + "} + 1, " + SPM.primes_on_the_line_b_0 + " of them. The primes are spread over the whole grid; the one-variable shape uses only its edge." : "",
  spiral_how: "The plane is drawn with a logarithmic radius, so that numbers of very different sizes fit: a point w is placed at distance log₁₀|w| from the centre, in its true direction. On this scale every power of z lies on one spiral, and each squaring doubles both the distance and the angle. The last step, subtracting i and taking the squared size, is too small to see at this scale; the line under the picture gives its numbers.",
  neighbours: "The orange dot is the number or grid point, and the green dots are its neighbours. On the number line there are two; on the square grid four (π ± 1, π ± i); on the triangular grid six. The numbers under the panels are a real example: the four neighbour norms are exactly the four possible point counts of the curve modulo N, and one of them is 130⁴.",
  grids: "Each bar is one grid; longer means more primes below 10^{40}. Orange bars are the grids x² + xy + m·y² of Euler's lucky numbers m; blue bars are the square and triangular grids. The number at the end of each bar is the richness, comparable across grids. The grid x² + 2y² has no bar because its formula always factors.",
  proof_curves: "Each bar is the average number of random curves a proof needed on one grid; the tick marks the most any single prime needed. Shorter is cheaper. The grids with two units need fewer tries because every second random curve is the right one.",
  family_compare: "The axis is logarithmic: each gridline is ten times the one before. The spiral formula has about twice the primes of the two-base family and about 1,300 times those of the one-variable shape in the same range of sizes, at almost the same richness. The difference that matters is not on the chart: only the spiral formula's primes come with a short proof.",
  wheel: DATA.wheel_figure ? "Each bar is the time to make the primes, split into sieving (blue) and writing out the list (green); shorter is better. " + (DATA.wheel_figure.fair ? "Both makers were timed in fresh processes with nothing else on the graphics card." : "The two bars were not measured under equal conditions: the wheel maker ran while another job shared the graphics card, so the true gap is larger than shown.") : "",
  roof30k: "Each bar is the length of the largest probable prime of the roof formula found by a stage of the project; longer is larger. These are probable primes, not proven ones.",
  spiral_hunt: "Each grey dot is a candidate z = a + bi left by the sieve; together they fill two quarter-rings, the outer one for L = 4,096 (about 24,000 digits) and the inner one for L = 8,192 (about 46,000 digits). The blue block is the batch of 8,192 candidates tested in round 30, those with the smallest b; the stars are the six proven primes found in it. A larger a² + b² gives a larger number, so moving outwards across a ring means more digits.",
  spiral_tuned: "Each bar is a program's speed, in numbers tested per second with 8,192 candidates on the card at once; longer is better. Grey bars are the roof formula and the spiral program before tuning, the blue bar the spiral program after it. Left: about 24,000 digits. Right: about 46,000 digits, where the roof formula was not timed. Each bar is one 90-second timing in a fresh run, so differences of a few per cent mean nothing.",
  spiral_proofs: "Each pair of bars is one of the six primes. The grey bar is the first routine, which tried curves at random; the blue bar is the plain curve of Proposition 8.9. Left: curves tried before the proof succeeded. Right: minutes for the whole proof on one processor core. Shorter is better.",
  bigprime: "Each bar is the expected running time for one proven prime of 101,108 digits after one more change; shorter is better. These are expectations computed from measured rates. They are not times of actual runs: no prime of this size has been found.",
};
const num = (order, what) => (key) => { const i = order.indexOf(key); if (i < 0) throw new Error(`no ${what} ${key}`); return i + 1; };
const en = num(EORDER, "equation"), tn = num(TORDER, "table"), fn = num(FORDER, "figure");
let eqN = 0, tabN = 0, figN = 0;

const REFS = [
  ["asw", "A. Abatzoglou, A. Silverberg, A. V. Sutherland and A. Wong, A framework for deterministic primality proving using elliptic curves with complex multiplication, Math. Comp. 85 (2016), 1462–1483; arXiv:1404.0107. *"],
  ["azfg", "S. L. Aletheia-Zomlefer, L. Fukshansky and S. R. Garcia, The Bateman–Horn conjecture: Heuristic, history, and applications, Expo. Math. 38 (2020), 430–479; arXiv:1807.08899. *"],
  ["bach", "E. Bach, Improved approximations for Euler products, in: Number Theory, CMS Conf. Proc. 15, Amer. Math. Soc. (1995), 13–28."],
  ["bh", "P. T. Bateman and R. A. Horn, A heuristic asymptotic formula concerning the distribution of prime numbers, Math. Comp. 16 (1962), 363–367."],
  ["berl", "E. R. Berlekamp, Factoring polynomials over large finite fields, Math. Comp. 24 (1970), 713–735."],
  ["bern", "D. J. Bernstein, Doubly focused enumeration of locally square polynomial values, in: High Primes and Misdemeanours, Fields Inst. Commun. 41 (2004), 69–76."],
  ["bjorn", "A. Björn and H. Riesel, Factors of generalized Fermat numbers, Math. Comp. 67 (1998); doi:10.1090/S0025-5718-98-00891-6."],
  ["cohen", "H. Cohen, High precision computation of Hardy–Littlewood constants, preprint (1998). *"],
  ["dl", "F. Dress and B. Landreau, Polynômes de degré supérieur à 2 prenant beaucoup de valeurs premières, arXiv:1402.7312. *"],
  ["enge", "A. Enge, FastECPP over MPI, arXiv:2404.05506 (2024). *"],
  ["fiori", "A. Fiori, Lower bounds for the least prime in Chebotarev, Algebra Number Theory 13 (2019), 2199–2203; arXiv:1810.09566. *"],
  ["fw", "G. W. Fung and H. C. Williams, Quadratic polynomials which have a high density of prime values, Math. Comp. 55 (1990), 345–353."],
  ["gras", "M.-N. Gras, Table numérique du nombre de classes et des unités des extensions cycliques réelles de degré 4 de Q, Publ. Math. Fac. Sci. Besançon, Théorie des Nombres (1977/78); Special units in real cyclic sextic fields, Math. Comp. 48 (1987), 179–182."],
  ["hl", "G. H. Hardy and J. E. Littlewood, Some problems of ‘Partitio Numerorum’ III: on the expression of a number as a sum of primes, Acta Math. 44 (1923), 1–70."],
  ["hough", "P. Hough, A lower bound for biases amongst products of two primes, Res. Number Theory 3 (2017), Art. 19; arXiv:1610.01943. *"],
  ["ir", "K. Ireland and M. Rosen, A Classical Introduction to Modern Number Theory, 2nd ed., Graduate Texts in Mathematics 84, Springer (1990), chapter 18."],
  ["jw", "M. J. Jacobson Jr. and H. C. Williams, New quadratic polynomials with high densities of prime values, Math. Comp. 72 (2003), 499–519. *"],
  ["kara", "A. Karatsuba and Yu. Ofman, Multiplication of multidigit numbers on automata, Soviet Physics Doklady 7 (1963), 595–596 (Russian original 1962)."],
  ["kak", "Ç. K. Koç, T. Acar and B. S. Kaliski Jr., Analyzing and comparing Montgomery multiplication algorithms, IEEE Micro 16 (1996), 26–33."],
  ["lehmer", "E. Lehmer, Connection between Gaussian periods and cyclic units, Math. Comp. 50 (1988), 535–541."],
  ["mont", "P. L. Montgomery, Modular multiplication without trial division, Math. Comp. 44 (1985), 519–521."],
  ["oeis", "The On-Line Encyclopedia of Integer Sequences, sequences A331940 and A331950, oeis.org. *"],
  ["pari", "The PARI Group, PARI/GP version 2.15.4, pari.math.u-bordeaux.fr."],
  ["proth", "F. Proth, Théorèmes sur les nombres premiers, C. R. Acad. Sci. Paris 87 (1878), 926 (as usually cited; sources disagree and the original was not consulted)."],
  ["pzk", "Prime k-tuplets: record tables at pzktupel.de (consulted 28 November 2026). *"],
  ["riesel", "H. Riesel, Lucasian criteria for the primality of N = h·2^{n} − 1, Math. Comp. 23 (1969), 869–875."],
  ["rivin", "I. Rivin, Some experiments on Bateman–Horn, arXiv:1508.07821 (2015). *"],
  ["rd", "E. Ruiz Duarte, Geometric primality tests using curves of genus 1 & 2, arXiv:1710.04887 (2017). *"],
  ["shanks", "D. Shanks, The simplest cubic fields, Math. Comp. 28 (1974), 1137–1152."],
  ["solinas", "J. A. Solinas, Generalized Mersenne numbers, Technical Report CORR 99-39, Centre for Applied Cryptographic Research, University of Waterloo (1999)."],
  ["sor", "J. P. Sorenson, Sieving for pseudosquares and pseudocubes in parallel using doubly-focused enumeration and wheel datastructures, in: ANTS-IX, Lecture Notes in Comput. Sci. 6197 (2010), 331–339; arXiv:1001.3316. *"],
  ["trw", "H. te Riele and H. Williams, New computations concerning the Cohen–Lenstra heuristics, Experiment. Math. 12 (2003), 99–113. *"],
  ["wash", "L. C. Washington, A family of cyclic quartic fields arising from modular curves, Math. Comp. 57 (1991), 763–775."],
];
const cite = (...keys) => "[" + keys.map((k) => { const i = REFS.findIndex((r) => r[0] === k); if (i < 0) throw new Error("no ref " + k); return i + 1; }).join(", ") + "]";

// ---------- equations ----------
const mr = (t) => new MathRun(t);
const arr = (x) => (Array.isArray(x) ? x : [typeof x === "string" ? mr(x) : x]);
const msup = (b, e) => new MathSuperScript({ children: arr(b), superScript: arr(e) });
const msub = (b, s) => new MathSubScript({ children: arr(b), subScript: arr(s) });
const msubsup = (b, s, e) => new MathSubSuperScript({ children: arr(b), subScript: arr(s), superScript: arr(e) });
const mfrac = (n, d) => new MathFraction({ numerator: arr(n), denominator: arr(d) });
const msqrt = (x) => new MathRadical({ children: arr(x) });
function eq(key, children) {
  if (en(key) !== eqN + 1) throw new Error(`equation ${key} is out of order`);
  eqN += 1;
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const w = [700, CONTENT - 1400, 700];
  const cell = (i, kids, alignment) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ alignment, spacing: { before: 60, after: 60 }, children: kids })],
  });
  return new Table({
    width: { size: CONTENT, type: WidthType.DXA }, columnWidths: w,
    borders: { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none },
    rows: [new TableRow({ cantSplit: true, children: [
      cell(0, [], AlignmentType.LEFT),
      cell(1, [new OMath({ children })], AlignmentType.CENTER),
      cell(2, [new TextRun({ text: `(${eqN})` })], AlignmentType.RIGHT),
    ] })],
  });
}

// ---------- tables and figures ----------
function rawTable(head, rows, weights, opts = {}) {
  const sum = weights.reduce((a, b) => a + b, 0);
  const w = weights.map((x) => Math.floor((CONTENT * x) / sum));
  w[w.length - 1] += CONTENT - w.reduce((a, b) => a + b, 0);
  const size = opts.size || 18;
  const thin = { style: BorderStyle.SINGLE, size: 4, color: RULE };
  const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
  const cell = (t, i, header) => new TableCell({
    width: { size: w[i], type: WidthType.DXA }, margins: { top: 45, bottom: 45, left: 80, right: 80 },
    borders: header ? { bottom: thin } : undefined,
    children: [new Paragraph({
      children: runs(String(t), { size, bold: header, font: opts.mono && opts.mono.includes(i) && !header ? MONO : undefined }),
      spacing: { after: 0 },
    })],
  });
  return new Table({
    width: { size: CONTENT, type: WidthType.DXA }, columnWidths: w,
    borders: { top: thin, bottom: thin, left: none, right: none, insideHorizontal: none, insideVertical: none },
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: head.map((t, i) => cell(t, i, true)) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false)) })),
    ],
  });
}
function tbl(key, caption, head, rows, weights, opts = {}) {
  if (tn(key) !== tabN + 1) throw new Error(`table ${key} is out of order`);
  tabN += 1;
  return [
    new Paragraph({ keepNext: true, spacing: { before: 160, after: 80 }, children: runs(`**Table ${tabN}.** ${caption}`, { size: 19 }) }),
    rawTable(head, rows, weights, opts),
    new Paragraph({ children: [], spacing: { after: 160 } }),
  ];
}
const plainTable = (head, rows, weights, opts) => [rawTable(head, rows, weights, opts), new Paragraph({ children: [], spacing: { after: 160 } })];
function figure(key, file, widthPx, caption) {
  if (fn(key) !== figN + 1) throw new Error(`figure ${key} is out of order`);
  figN += 1;
  const data = fs.readFileSync(path.join(FIG, file));
  const w = data.readUInt32BE(16), h = data.readUInt32BE(20);
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 60 },
      children: [new ImageRun({ type: "png", data, transformation: { width: widthPx, height: Math.round((widthPx * h) / w) },
        altText: { title: `Figure ${figN}`, description: caption, name: `figure${figN}` } })],
    }),
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: !!READ[key], spacing: { after: READ[key] ? 80 : 220 }, children: runs(`**Figure ${figN}.** ${caption}`, { size: 19 }) }),
    ...(READ[key] ? [new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 220, line: 260 }, indent: { left: 300, right: 300 },
      children: [new TextRun({ text: `How to read Figure ${figN}. `, bold: true, size: 19 }), ...runs(READ[key], { size: 19 })] })] : []),
  ];
}

// ---------- data-dependent pieces ----------
const roofT = T ? T["22B"] : null;
const c1002 = T ? T["22C"].find((r) => r.digits > 1000) : null;
const pvRange = PV ? `${Math.min(...PV.map((x) => x.ratio)).toFixed(2)} to ${Math.max(...PV.map((x) => x.ratio)).toFixed(2)}` : "";
const bigRows = BIG ? BIG.rows : null;
const big10k = bigRows ? bigRows[2] : null;
const nPass = REG.filter((r) => r[2] === "Pass").length, nFail = REG.filter((r) => r[2] === "Fail").length;
const EX = DATA.examples;
const EC = ECPP ? { top: ECPP.proved[ECPP.proved.length - 1], f: ECPP.fit } : null;
const ecForm = (r) => "2^{" + r.bits + "} − " + r.c;
const sieveTo = (x) => "10^{" + Math.round(Math.log10(x)) + "}";
const P30form = P30 ? P30.primes.filter((x) => x.proven)[0].form.replace(/\^(\d+)/g, "^{$1}").replace(/ - /g, " − ").replace(/\*/g, "·") : "";

// ====================================================================================================
const body = [
  // ---------- title block ----------
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 600, after: 240 }, children: [new TextRun({ text: "Woven polynomials with large Bateman–Horn constants, and GPU generation of primes just below a power of two", bold: true, size: 34 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "A computational report", size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Malcolm Christopher", size: 24 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 80 }, children: [new TextRun({ text: "Draft of 1 December 2026. Not peer reviewed.", size: 20, color: INK2 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 360 }, children: [new TextRun({ text: "Programs and data: https://github.com/Neon-Sparks/prime-rich-polynomials", size: 20, color: INK2 })] }),
  new Paragraph({
    alignment: AlignmentType.JUSTIFIED, indent: { left: 500, right: 500 }, spacing: { after: 120, line: 270 },
    children: [new TextRun({ text: "Abstract. ", bold: true, size: 20 }), ...runs(
      "We report computations on two questions: how often a polynomial can take prime values, and how fast primes of 80 to 44,000 digits can be produced on one consumer graphics card. "
      + "(i) For the quadratics n² + n + A we describe a GPU implementation of doubly-focused enumeration. It recovers the published record constants and finds A = 7973353767905339111 with Hardy–Littlewood constant C = 5.4415815 (for a quadratic, C denotes the constant C(D) of the literature, half the richness C(F) used elsewhere in this report, so this is richness 10.88), certified through its class number under GRH, and a 69-digit A for which " + (BACH ? "we show, under ERH, that " + erh69 + ", above the largest published value 5.65726388; its class number has not been computed. " : "the numerical value is C = 5.84198, above the published maximum 5.65726388 but not yet certified. ")
      + "(ii) We use __woven polynomials__, the minimal polynomials of sums of roots of k quadratics, whose root fields are multiquadratic of degree 2^{k}. Up to a change of variable these are generalised Swinnerton-Dyer polynomials, a name our literature searches missed; what is ours is their use for large Bateman–Horn constants, a covering search for their constants, a class-number formula and the examples. We give explicit polynomials of degree 4, 8 and 16 with Bateman–Horn constants 12.27, 14.15 and 15.77, confirmed through the class numbers of the 2^{k} − 1 quadratic subfields. We found no comparable values in the literature for degree 3 or more. "
      + "(iii) We verify experimentally that, once a sieve is applied, such polynomials give no more primes per primality test than consecutive integers do, as Mertens' theorem predicts. "
      + "(iv) Candidates N = 2^{b} − (n² + n + A) admit a very cheap modular reduction. "
      + (DEEP ? `With a sieve to 10^{9}, our GPU implementation produces ${(DEEP.rows[0].deep_primes_per_second / 1e6).toFixed(1)} × 10^{6} probable primes per second at 78 digits, ${(DEEP.rows[2].deep_primes_per_second / 1e4).toFixed(1)} × 10^{4} at 309 digits and about ${fmt(DEEP.rows[3].deep_primes_per_second)} at 1,002 digits. `
        : "Our GPU implementation produces 7.9 × 10^{6} probable primes per second at 78 digits and 3.5 × 10^{4} at 309 digits. ")
      + (RACE ? `On the same candidates the GPU test is ${Math.round(RACE.rows[1].ratio)} times faster at 309 digits than GMP on twelve processor threads, and ${Math.round(RACE.rows[3].ratio)} times at 5,010 digits. ` : "")
      + (PV ? `A variant covered by Proth's theorem yields proven primes at ${pvRange} of that rate` + (PB ? `, and proven primes of ${P30 ? fmt(P30.digits) + " and " : ""}10,019 digits` : "") + ". " : "")
      + (PV && PB && NTT && TR ? `With a GPU sieve continued to 10^{13} and an exact squaring by a number-theoretic transform, the measured rate at 101,108 digits corresponds to one proven prime in about ${nttHours(1e13).hours.toFixed(1)} hours; no run at that size has been made. ` : "")
      + (EC ? `The primes of the roof formula itself have no such shape: a general proof (ECPP) of one of ${fmt(EC.top.digits)} digits took ${fmt(EC.top.seconds_proof / 60)} minutes on one processor thread, and extrapolation puts a proof at 10,019 digits at ${EC.f.days_from_fit.toFixed(0)} to ${EC.f.days_from_last_two.toFixed(0)} days, which was not attempted. ` : "")
      + (RN30_OK.length ? `The roof formula itself, with the same squaring and a sieve to 10^{12}, gives probable primes of ${fmt(RN30.digits)} digits. ` : "")
      + (SP ? "We also test a two-variable family N(z) = |z^{L} − i|² over the Gaussian integers, whose primes can be proven with an elliptic curve whose number of points is known in advance; for every prime of the family it is the curve y² = x³ − x, a consequence of a classical theorem. " : "")
      + (SP && S4 ? `On the GPU at L = 4,096 one batch of ${fmt(S4.tested)} candidates gave ${S4.found_by_gpu} probable primes of ${fmt(Math.min(...S4P.map((x) => x.digits)))} to ${fmt(Math.max(...S4P.map((x) => x.digits)))} digits, and all ${S4.proven} are proven` + (SGRATE && ROOF24 ? `; its tests ran ${(SGRATE.tests_per_second / ROOF24.tests_per_second).toFixed(2)} times as fast as the roof formula's at the same size, short of the 1.3 fixed in advance` : "") + ". " : "")
      + (SP && S8 && S8P.length ? `At L = 8,192 it gave a proven prime of ${fmt(Math.max(...S8P.map((x) => x.digits)))} digits. ` : "")
      + "Every experiment had its pass criterion fixed in advance; failed tests are reported.", { size: 20 })],
  }),
  new Paragraph({
    indent: { left: 500, right: 500 }, spacing: { after: 360 },
    children: runs("**2020 Mathematics Subject Classification.** 11N32, 11Y11, 11R29, 11Y16.  **Keywords.** Bateman–Horn conjecture, prime-producing polynomials, multiquadratic fields, class numbers, primality testing, GPU computing.", { size: 19 }),
  }),

  // ---------- 1 ----------
  sec("1. Introduction"),
  p("Euler observed that n² + n + 41 is prime for n = 0, …, 39. The modern explanation is that no prime below 41 divides any value of this polynomial. For an irreducible polynomial F with integer coefficients, the Bateman–Horn conjecture " + cite("bh") + " (for quadratics, Conjecture F of Hardy and Littlewood " + cite("hl") + ") makes this quantitative: the density of prime values of F is governed by a constant C(F) that is large exactly when F has few roots modulo small primes. Fung and Williams " + cite("fw") + " and Jacobson and Williams " + cite("jw") + " searched for quadratics n² + n + A with C as large as possible, using special-purpose sieving hardware and class-number computations; their results have stood since 2003. A survey of the conjecture and its uses is " + cite("azfg") + "."),
  p("This report describes a series of experiments carried out on one desktop computer with one graphics card (GPU). The starting question was practical: can primes be found faster by choosing candidates from prime-rich polynomials? The answer, as expected from the theory, is no (Section 6), and the work then divided into two strands: polynomials with large C(F) for their own sake, and fast primality testing on a GPU."),
  sub("1.1. Results"),
  ...steps([
    "**A GPU search for quadratics** (Sections 3 and 4). An implementation of doubly-focused enumeration " + cite("bern", "sor") + " examines 10^{17} values of A per second. It finds n² + n + 7973353767905339111 with C = 5.4415815 (certified; C means C(D), half the richness C(F), which is 10.88), which exceeds the published values for discriminants of up to 30 digits, and a 69-digit A with " + (BACH ? erh69 + " under ERH, above the largest published value." : "C = 5.84198 (numerical only).") + "",
    "**Cyclic families of degree 3 to 6** (Appendix F.1). At equal search effort the best constant found increases with the degree, provided the family has no fixed small prime at which every member has a root.",
    "**Woven polynomials** (Section 5). A construction from k quadratics that yields Galois polynomials of degree 2^{k}, a covering search for its constants, and a formula for C(F) through quadratic class numbers. Explicit examples reach C(F) = 15.77 at degree 16.",
    "**Sieving and richness are one resource** (Section 6). Sieved to 10^{5}, every candidate source we tried has prime density between 19.2 and 21.3 times that of random integers; Mertens' theorem gives 20.5.",
    "**Primality testing on a GPU** (Sections 7.1 to 7.5). A Montgomery-form Fermat test in CUDA; the __roof formula__ N = 2^{b} − (n² + n + A), whose reduction costs two word multiplications per limb; a Proth-type variant whose primes are proven; a sieve to 10^{9} on the GPU; and measurements up to 10,019 digits with Karatsuba squaring and a first FFT squaring.",
    ...(NTT && TR ? ["**Proven primes at large sizes** (Sections 7.5 to 7.9). The Proth-type variant with settings tuned by measurement, a GPU sieve continued from 10^{9} to 10^{13} with a rebuilt prime maker that gives the same primes (Section 7.8), and an exact squaring by a number-theoretic transform. It gives proven primes of 10,019 and 30,209 digits, and at 101,108 digits a measured rate that corresponds to one proven prime in about " + nttHours(1e13).hours.toFixed(1) + " hours. No run at that size has been made."] : []),
    ...(EC ? ["**A general proof for a roof prime** (Section 7.11). PARI's ECPP proves the roof prime " + ecForm(EC.top) + " of " + fmt(EC.top.digits) + " digits in " + fmt(EC.top.seconds_proof / 60) + " minutes on one processor thread, with a certificate that checks. The time grows like digits^{" + EC.f.exponent_all_points.toFixed(1) + "}, so a proof of one of the 10,019-digit roof primes is extrapolated to take " + EC.f.days_from_fit.toFixed(0) + " to " + EC.f.days_from_last_two.toFixed(0) + " days; it was not attempted."] : []),
    ...(RN ? ["**The roof formula at 30,209 digits** (Section 7.10). The roof formula itself with the transform squaring and a sieve stage from 10^{9} to 10^{12}" + (RN_RATE ? ": " + RN_RATE.tests_per_second.toFixed(2) + " tests per second at 30,209 digits" : "") + (RN30 ? (RN30_OK.length ? ", and " + RN30_OK.length + " probable prime" + (RN30_OK.length > 1 ? "s" : "") + " of " + fmt(RN30.digits) + " digits." : "; one batch of " + fmt(RN30.digits) + "-digit candidates held no confirmed probable prime.") : ". A search for a prime of that size had not finished when this draft was built.")] : []),
    ...(SP && SP["36B"] && SP["36D4"] && SP["36E"] ? ["**A new shape** (Section 8). The spiral formula N(z) = |z^{L} − i|², with z running over the Gaussian integers. Up to " + SP["36B"].largest_spiral_prime_digits + " digits it gives " + fmt(SP["36B"].times_as_many_primes) + " times as many primes as a^{16} + 1 and about " + (SP["36F"] ? (SP["36B"].spiral_primes / SP["36F"].primes).toFixed(0) : "two") + " times as many as the older two-base family a^{16} + b^{16} " + cite("bjorn") + ", at the same richness; all " + SP["36D4"].proven + " of its primes tested, up to " + SP["36D4"].digits[1] + " digits, were proven with a curve whose number of points is known in advance; and its arithmetic fits a transform with one word per complex digit. The proof idea is known " + cite("asw") + "." + (S4 ? " On the GPU (Section 8.6) one batch at L = 4,096 gave " + S4.proven + " proven primes of about 24,000 digits; its speed was " + (SGRATE && ROOF24 ? (SGRATE.tests_per_second / ROOF24.tests_per_second).toFixed(2) + " times the roof formula's, below the pass mark of 1.3" : "measured against the roof formula") + ". For every prime of the family the right curve is y² = x³ − x, so the proof needs no search (Section 8.7)." + (S8 ? (S8P.length ? " At L = 8,192 a proven prime of " + fmt(Math.max(...S8P.map((x) => x.digits))) + " digits followed (Section 8.8)." : " A batch at L = 8,192 gave no proven prime (Section 8.8).") : " A batch at L = 8,192, about 46,000 digits, had not finished when this draft was built (Section 8.8).") : " Nothing has been run on the GPU.") + " The reason it can be proven, a neighbour rule that is surely known, carries over to seven other grids, six of them belonging to Euler's lucky numbers (Section 8.5)."] : []),
    "**Negative results** (Section 6 and Appendix F). Among them: weights of rows k·2^{n} − 1 predict the number of primes in a row but not the yield per test; and the Chebyshev bias of primes modulo 4, although clearly visible, has no predictive value.",
  ]),
  sub("1.2. The three methods at a glance"),
  p("Three constructions carry the main results. Everything else in this report is either a tool for them or a side experiment."),
  ...bullets([
    "**Quadratic (“2D”).** F(n) = n² + n + A. Best certified constant: A = 7973353767905339111, C(F) = 10.88. Largest: the 69-digit A of Appendix A, C(F) = 11.68" + (BACH ? `, more precisely between ${(2 * b69.C_low).toFixed(2)} and ${(2 * b69.C_high).toFixed(2)} under ERH (Proposition 4.2)` : " (numerical)") + ". For producing primes of a requested size, A is instead built on the spot (Remark 3.2).",
    "**Woven.** The minimal polynomial of β_{1} + m_{2}β_{2} + ⋯ + m_{k}β_{k}, where β_{i} is a root of y² + y + A_{i} (Definition 5.1). Best of degree 4: n⁴ + 4n³ + " + EX.quartic_gpu[2] + "n² + " + EX.quartic_gpu[3] + "n + " + EX.quartic_gpu[4] + ", C(F) = 12.27. Best of degree 16: constants (247757, 9928954, 25953312847774, 10225837932040), multipliers (1, 1, 2, 2), C(F) = 15.77.",
    "**Roof.** N(n) = 2^{b} − (n² + n + A) with b a multiple of 32 and A < 2^{61} (Definition 7.2). It is not rich; it is cheap to test.",
  ]),
  ...tbl("glance", "The three methods without a sieve and with one. Richness is that of the candidates reaching the primality test; rates are probable primes per second on the GPU (Sections 6 and 7).", ["Method", "Digits", "Richness, no sieve", "Richness, sieved to 10^{5}", "Primes per second, no sieve", "Primes per second, best sieve to 10^{5}"],
    [["Quadratic, A built on the spot", "2D formula"], ["Woven, k = 2", "Woven, two shapes"], ["Woven, k = 3", "Woven, three shapes"], ["Woven, k = 4", "Woven, four shapes"], ["Roof", "Roof formula"]].map(([label, key]) => {
      const g = DATA.glance[key];
      const best = Math.max(...Object.values(g).map((x) => x.primes_per_second));
      return [label, String(g["0"].digits), g["0"].richness.toFixed(2), g["100000"].richness.toFixed(2), fmt(g["0"].primes_per_second), fmt(best)];
    }), [1.7, 0.6, 0.9, 1, 1.2, 1.3]),
  p("Two things can be read from Table " + tn("glance") + ". Unsieved, the woven polynomials deliver far better candidates than the others. Sieved, all five deliver the same quality, and the rate is then decided by the cost of one test, which is where the roof formula wins at equal size."
    + (DEEP ? " With the deeper sieve of Section 7.4 the roof formula reaches " + fmt(DEEP.rows[0].deep_primes_per_second) + " primes per second at 78 digits and " + fmt(DEEP.rows[2].deep_primes_per_second) + " at 309 digits." : "")),
  p("Table " + tn("largest") + " lists the largest prime of each kind in this report. The shape of the first makes one exponentiation a proof (Proposition 7.3). The primes of the roof formula have no such shape and need a general proof, which is far slower than finding them (Section 7.11)."),
  ...tbl("largest", "The largest primes found, by kind.", ["Kind", "Number", "Digits", "Status", "Section"], [
    ...(P30 ? [["Easy shape (Proth-type)", P30form, fmt(P30.digits), "Proven (Proposition 7.3)", "7.5"]] : []),
    ...(EC ? [["Roof formula", ecForm(EC.top), fmt(EC.top.digits), "Proven by ECPP; certificate checked", "7.11"]] : []),
    ...(S8P.length ? (() => { const x = S8P.slice().sort((u, v) => v.digits - u.digits)[0]; return [["Spiral formula", "|(" + x.a + " + " + x.b + "i)^{8192} − i|²", fmt(x.digits), "Proven (curve y² = x³ − x)", "8.8"]]; })() : []),
    ...(S4P.length ? (() => { const x = S4P.slice().sort((u, v) => v.digits - u.digits)[0]; return [["Spiral formula", "|(" + x.a + " + " + x.b + "i)^{4096} − i|²", fmt(x.digits), "Proven (curve with known count)", "8.6"]]; })() : []),
    ...(RN30_OK.length ? [["Roof formula", "2^{" + RN30.bits + "} − c for " + RN30_OK.length + " value" + (RN30_OK.length > 1 ? "s" : "") + " of c (Appendix A)", fmt(RN30.digits), "Probable prime only", "7.10"]] : []),
    ...(big10k && N10K ? [["Roof formula", "2^{33280} − c for " + N10K + " values of c (Appendix A)", fmt(big10k.digits), "Probable prime only", RN ? "7.3, 7.4, 7.10" : "7.3, 7.4"]] : []),
  ], [1.3, 2.4, 0.6, 1.5, 0.6]),
  ...(SP ? [p("A fourth construction, the spiral formula of Section 8, was tested first on small numbers and then in one run on the graphics card. It is not one of the three methods that carry the main results.")] : []),
  sub("1.3. What is and is not claimed"),
  ...bullets([
    "Woven polynomials are not new as polynomials: up to a change of variable they are generalised Swinnerton-Dyer polynomials " + cite("berl") + ", a name that our two literature searches missed and an outside review supplied (Section 5.2). What is claimed is their use to obtain large Bateman–Horn constants, the covering search, the class-number formula and the examples. Those searches found no published constant above 7.2 for degree 3 or more; they were limited (Section 5.5).",
    "All class numbers were computed with PARI's `quadclassunit` " + cite("pari") + ", whose output is correct under GRH. Published records are conditional in the same way.",
    "Values described as __numerical__ are truncated Euler products, cross-checked by counting primes. They are not certified.",
    "For the 69-digit quadratic we prove an interval under ERH (Proposition 4.2), not an exact value.",
    "Primes from the speed experiments are probable primes (one Fermat test), except where a proof is stated.",
    "Speed ratios against a CPU use one core of Python as the baseline unless stated. Section 7.12 gives a measured comparison with GMP on all processor threads.",
    ...(SP ? ["The spiral formula (Section 8) is not claimed to be new: its proof idea is known " + cite("asw") + ", two-variable families at a fixed exponent are older " + cite("bjorn") + ", and a deeper search that did not find the family itself is not proof of novelty (Section 8.9). The neighbour rule of Section 8.5 and the plain curve of Section 8.7 are surely known, the latter in special cases in print. The spiral formula's only measured speed is " + (SGRATE && ROOF24 ? (SGRATE.tests_per_second / ROOF24.tests_per_second).toFixed(2) + " times the roof formula's at about 24,000 digits, below the pass mark of 1.3, with nothing tuned" : "not yet measured") + "."] : []),
    "Comparing constants across degrees is of limited meaning: the count of prime values is governed by C(F)/deg F (Remark 5.6).",
  ]),
  sub("1.4. Method of work and plan of the paper"),
  p("Before each experiment a pass criterion and a prediction were written into the project file `TESTS.md`, and results were added without altering the criteria. Scores were fitted on small primes only and then compared with counts of actual prime values. Final constants were recomputed by independent code. Of " + REG.length + " tests with a pass criterion, " + nPass + " passed and " + nFail + " failed; Appendix C lists them all. The programs, data and commands needed to repeat each result are described in Appendices D and E."),
  p("The three main methods are treated in Sections 3 and 4 (quadratics), 5 (woven polynomials) and 7 (the roof formula and primality testing), with the role of the sieve in Section 6. Section 7 also contains the proven primes: the Proth-type variant with its proven primes of 10,019 and 30,209 digits (Section 7.5), its tuning at large sizes (Section 7.6), the sieve to 10^{13} (Section 7.7), a faster prime maker for that sieve (Section 7.8), the transform squaring (Section 7.9), the roof formula itself carried to 30,209 digits with that squaring and a deeper sieve (Section 7.10), and a general proof by ECPP of a roof prime of 2,004 digits (Section 7.11). Section 8 reports a new shape, the spiral formula: tests on small numbers (Sections 8.1 to 8.4), the neighbour rule behind its proofs and its sibling formulas on seven other grids (Section 8.5), the first runs on the graphics card with six proven primes of about 24,000 digits (Section 8.6), a proof that needs no search for the curve (Section 8.7), a run at about 46,000 digits (Section 8.8), and what is known of all this in print (Section 8.9). Section 9 gives the limitations and open questions. Side experiments are collected in Appendix F. Section 10 lists the claims that most need independent checking, and how to check them."),
  p("__For readers who are not mathematicians.__ Each method is introduced by a shaded paragraph headed “In plain terms”, which says what the method does without formulas. Most are followed by a “Worked calculation” on numbers small enough to check by hand, and each figure is followed by a note on how to read it. A specialist can skip these parts; they make no claim beyond those of the surrounding text."),
  p("The computations, the programs and the text of this report were produced with the assistance of an AI system (Claude, Anthropic), working under the author's direction. No part of the work has been reviewed by a mathematician."),

  // ---------- 2 ----------
  sec("2. Preliminaries"),
  sub("2.1. The Bateman–Horn constant"),
  plain("Richness answers one question: compared with a whole number of the same size picked at random, how much more likely is a value of the formula to be prime? A random number of 100 digits is prime about once in 230 tries, and a value of a formula of richness 10 about once in 23. The constant is built up one prime at a time. If a prime p never divides any value of the formula (we say the formula dodges p), that prime multiplies the richness by p/(p − 1). If p divides more of the values than it divides among ordinary numbers, it lowers the richness. A rich formula is one that dodges many small primes."),
  p("Let F ∈ Z[x] be irreducible with positive leading coefficient, and let ω(p) denote the number of roots of F modulo the prime p. Assume ω(p) < p for all p. The Bateman–Horn conjecture " + cite("bh") + " asserts that"),
  eq("bh", [mr("#{ 1 ≤ n ≤ x : |F(n)| prime }  ~  C(F) "), msubsup("∫", "2", "x"), mfrac("dt", "log |F(t)|"), mr(",")]),
  eq("c", [mr("C(F) = "), msub("∏", "p"), mr(" "), mfrac("1 − ω(p)/p", "1 − 1/p"), mr(".")]),
  thm("Definition 2.1", "The richness of F is the constant C(F) of (" + en("c") + "). It is the conjectured ratio between the probability that F(n) is prime and the probability that a random integer of the same size is prime."),
  p("For F(n) = n² + n + A put D = 1 − 4A and let χ_{D} be the Kronecker symbol. If A is even every value is even, so let A be odd. Then ω(2) = 0 and ω(p) = 1 + χ_{D}(p) for odd p. The literature on quadratics " + cite("fw", "jw") + " uses the constant"),
  eq("cd", [mr("C(D) = "), msub("∏", "p > 2"), mr(" "), new MathFraction({ numerator: [mr("p − 1 − "), msub("χ", "D"), mr("(p)")], denominator: [mr("p − 1")] }), mr(" = "), mfrac("C(F)", "2"), mr(".")]),
  p("Thus Euler's polynomial has C(D) = 3.3197732 and C(F) = 6.6395. In this report “C =” for a quadratic always means C(D), and “richness” always means C(F). We write A > 0 for n² + n + A, so that D < 0; the published overall maximum is for a negative A."),
  thm("Definition 2.2", "The score of F to the bound P is the product (" + en("c") + ") restricted to p < P. The measured richness of F over n ≤ M is the number of n ≤ M with |F(n)| prime, divided by the sum of 1/log |F(n)| over the same n."),
  p("We say that F __dodges__ p when ω(p) = 0. The __digits__ of F are the decimal digits of its values over the range of n in use."),
  rem("Example", "For n² + n + 41 we have D = −163, and −163 is a non-residue of every odd prime below 41. So ω(p) = 0 for all p < 41, while ω(41) = ω(43) = ω(47) = ω(53) = 2 and ω(59) = 0. The primes below 41 alone contribute ∏ (1 − 1/p)^{−1} = " + EX.euler_product_below_41.toFixed(2) + " to (" + en("c") + "); the larger primes, some of which do divide values, bring the product to C(F) = 6.64."),
  worked("The values of n² + n + 41 are 41, 43, 47, 53, …, all odd, so the prime 2 never divides one: ω(2) = 0, and the factor of 2 in (" + en("c") + ") is (1 − 0/2)/(1 − 1/2) = 2. In the same way 3, 5 and 7 give 3/2, 5/4 and 7/6, and 2 × 1.5 × 1.25 × 1.1667 = 4.375. After only four primes the values are already 4.4 times as likely to be prime as ordinary numbers. Continuing to 37 gives 6.72. The prime 41 does divide some values, those with n ≡ 0 or 40 (mod 41), so ω(41) = 2 and its factor is (1 − 2/41)/(1 − 1/41) = 39/40 = 0.975, which lowers the product a little. Taken over all primes the product settles at 6.64."),
  sub("2.2. Equipment"),
  p("Intel i5-11400F (6 cores, 12 threads), 32 GB of memory, NVIDIA RTX 4070 (12 GB), Windows 11. Programs are in Python 3.13 with NumPy; GPU kernels are written in CUDA C and compiled at run time through CuPy 14.2. Class groups, polynomial roots modulo p, resultants and primality proofs use PARI 2.15.4 " + cite("pari") + " through the `cypari` package."),

  // ---------- 3 ----------
  sec("3. Enumerating prime-dodging constants on a GPU"),
  plain("The aim is to find constants A for which n² + n + A is never divisible by 2, by 3, by 5 and so on, as far up the list of primes as possible. Whether a prime p can ever divide a value depends only on the remainder that A leaves on division by p, so each prime has a short list of good remainders. Trying every A in turn is far too slow, because good ones are rare. The program instead builds only numbers that already have good remainders for the first fifteen or so primes, by combining a good choice for one half of those primes with a good choice for the other half. It then checks the next primes 64 candidates at a time, with one bit for each candidate."),
  p("The problem is to find, among A below a bound, those for which n² + n + A dodges every prime up to some limit, and then to maximise the score. Enumerating all A is hopeless: only 1,440 of every 510,510 residues dodge the primes up to 17. We use doubly-focused enumeration, introduced by Bernstein " + cite("bern") + " and used by Sorenson for pseudosquares " + cite("sor") + "."),
  rem("Algorithm 3.1 (two-sided enumeration)", ""),
  ...steps([
    "Split the first primes into two sets G_{1}, G_{2} with products M_{1}, M_{2}, and put M = M_{1}M_{2}. For each set, list the residue classes of A that dodge all of its primes: for odd p these are the classes with (1 − 4A | p) = −1, and for p = 2 the odd A.",
    "By the Chinese remainder theorem every pair of classes corresponds to exactly one A below M, of the form A ≡ u_{1} + u_{2} (mod M) with M_{2} | u_{1} and M_{1} | u_{2}. Only these A are visited. Sort the u_{2}; then for each u_{1} one index marks where u_{1} + u_{2} first exceeds M.",
    "For each further prime q (up to 139 in the full sweeps) and each residue a of u_{1} modulo q, precompute a bit vector, one bit for each u_{2}, recording whether (a + u_{2}) mod q is a dodging class. One GPU thread treats one u_{1} and one 64-bit word of the u_{2} list: it forms the AND of the vectors over all q and stops as soon as the word is zero. At the word containing the wrap index, the two parts use the vectors for a and for a − M mod q.",
    "Score the survivors on the GPU by table lookup for all primes below 3,000. Refine the best with Euler's criterion for all primes below 10^{6}, and the best of those to 10^{7} and 10^{8}.",
  ]),
  worked("Take the primes 2, 3, 5 and 7. The polynomial dodges 2 when A is odd, 3 when A leaves remainder 2, 5 when A leaves remainder 1 or 2, and 7 when A leaves remainder 3, 4 or 6. That is 1 × 1 × 2 × 3 = 6 good combinations out of 2 × 3 × 5 × 7 = 210. Split the primes into {2, 3} and {5, 7}. The first pair allows one remainder modulo 6, namely 5. The second allows six remainders modulo 35, namely 6, 11, 17, 27, 31 and 32. For the first pair take the multiple of 35 that leaves remainder 5 modulo 6, which is u_{1} = 35. For the second take the multiples of 6 that leave those six remainders modulo 35, which are u_{2} = 6, 66, 102, 132, 186 and 192. The sums u_{1} + u_{2}, reduced modulo 210, are 41, 101, 137, 167, 11 and 17. These are exactly the six values of A below 210 that dodge 2, 3, 5 and 7, and they were found without looking at the other 204. Three of them, 11, 17 and 41, are Euler's classical constants. The full program does the same with all the primes up to 47 or 53 shared between the two sides, which gives millions of remainders on each side."),
  rem("Remark 3.2 (forced primes)", "C(D) does not depend on the size of A. Following Lehmer and " + cite("jw") + ", write A = A_{0} + L·t, where L is the product of all primes up to P_{0} and A_{0} is chosen by the Chinese remainder theorem to dodge each of them. Algorithm 3.1 is then applied to t, starting from the primes above P_{0}. The method is that of " + cite("jw") + "; the difference here is the number of candidates scored: 7.1 × 10^{7} survivors of 3.3 × 10^{14} pairs in a ten-minute run, against the first 40 to 500 solutions per job in " + cite("jw") + "."),
  ...tbl("engine", "Runs of the search program. A pairing is one pair of residue classes examined.", ["Run", "Range", "Pairings", "Time", "Best C found"], [
    ["Level 47", "A < 6.15 × 10^{17}", "5.2 × 10^{12}", "36 s", "5.27655"],
    ["Level 53", "A < 3.26 × 10^{19}", "1.35 × 10^{14}", "322 s", "5.44145"],
    ["Forced, P_{0} = 131", "A of at most 69 digits", "3.3 × 10^{14}", "600 s", "5.84198"],
    ["Forced, P_{0} = 401", "A of 182 digits", "", "600 s", "6.29257"],
  ], [1.3, 1.5, 1, 0.6, 0.9]),
  p("__Checks.__ On four small instances the GPU's list of survivors equals a brute-force list exactly (17, 7,749, 252 and 78,303 survivors). The program returns 3.31977 for A = 41 and 5.08711 for the formula of " + cite("fw") + " (published: 3.3197732 and 5.0870883), and the level-53 sweep finds the record formulas of " + cite("fw") + " and of the exhaustive search in " + cite("jw") + " without being told of them. The sweep to 3.26 × 10^{19} covers 10^{17} values of A per second; a direct scan on the CPU covered 4 × 10^{8}."),

  // ---------- 4 ----------
  sec("4. Quadratic polynomials"),
  plain("The search of Section 3 scores a formula from the small primes only. The exact richness involves every prime at once, and no direct count can give that. A classical result gets round the difficulty: the infinite product equals a simple expression in one whole number attached to the formula, its class number h, times a correction that settles very quickly. Computing h therefore certifies the constant. When the numbers are too large for h to be computed, a second result gives a guaranteed range in place of an exact value, provided a famous unproved statement, the Extended Riemann Hypothesis (ERH), is true."),
  ...tbl("quad", "Quadratics found. The constants A_{69} and A_{182} are given in Appendix A.", ["Polynomial", "C(D)", "C(F)", "Status"], [
    ["n² + n + 7973353767905339111", "5.4415815", "10.883", "Certified, h = 271,570,852. Dodges every prime below 163. Of its first 10^{5} values, 25,273 are prime."],
    ["n² + n + A_{69}", "5.84198", "11.684", "Numerical: 5.84168, 5.84233, 5.84198 to 10^{6}, 10^{7}, 10^{8}. Dodges every prime below 311. Of its first 10^{5} values, 7,428 are probable primes, giving 5.816." + (BACH ? " Under ERH, " + b69.C_low.toFixed(5) + " < C(D) < " + b69.C_high.toFixed(5) + " (Proposition 4.2)." : "") + ""],
    ["n² + n + A_{182}", "6.29257", "12.585", "Numerical. Dodges every prime below 599. Not comparable with published values, which have discriminants of at most 72 digits."],
  ], [1.7, 0.7, 0.6, 3]),
  thm("Proposition 4.1", "Let A be odd and positive, D = 1 − 4A < −4, and h(D) the class number of the order of discriminant D. Then"),
  eq("cert", [mr("C(D) = "), mfrac("2", "3"), mr(" · "), new MathFraction({ numerator: [msqrt("|D|")], denominator: [mr("π h(D)")] }), mr(" · "), msub("∏", "p > 2"), mr(" "),
    new MathFraction({ numerator: [mr("1 − "), msub("χ", "D"), mr("(p)/(p − 1)")], denominator: [mr("1 − "), msub("χ", "D"), mr("(p)/p")] }), mr(",")]),
  p("and the product converges absolutely, each factor being 1 + O(p^{−2})."),
  proof("Since D ≡ 5 (mod 8) we have χ_{D}(2) = −1, so the Euler product gives 1/L(1, χ_{D}) = (3/2) ∏_{p > 2} (1 − χ_{D}(p)/p). Dividing (" + en("cd") + ") by this identity and using the class number formula L(1, χ_{D}) = π h(D)/√|D| gives the statement. Each factor equals 1 − χ_{D}(p)/(p(p − 1)) + O(p^{−3})."),
  worked("For Euler's n² + n + 41 we have D = 1 − 4·41 = −163 and h = 1. The first part of (" + en("cert") + ") is (2/3)·√163/π = (2/3) × 12.767/3.1416 = 2.7093. The product in (" + en("cert") + "), taken over the primes below 10^{6}, is 1.22534. Multiplying the two gives 3.31977, the published value of C(D)."),
  p("Primes up to 10^{7} leave an error below 10^{−8} in the product. Table " + tn("cert") + " shows that the method reproduces the published constants to every published digit. PARI's two class-number routines (`quadclassunit` and the Shanks-based `qfbclassno`) agree on every row."),
  ...tbl("cert", "Certification through class numbers.", ["A", "h(D)", "C(D) from (" + en("cert") + ")", "Published"], [
    ["41", "1", "3.3197732", "3.3197732"],
    ["132874279528931", "1,185,668", "5.0870883", "5.0870883 " + cite("fw")],
    ["3399714628553118047", "179,800,672", "5.3670819", "5.3670819 " + cite("jw")],
    ["7973353767905339111", "271,570,852", "5.4415815", "new"],
  ], [1.5, 0.9, 1.1, 1]),
  p("The certification of A_{69} requires the class group of a 70-digit discriminant. That computation had used more than eight hours of processor time when this draft was written and had not finished; PARI's general routine is not the specialised one of " + cite("jw") + ", and it may not finish in reasonable time."),
  ...(BACH ? [
    p("There is a second route, which needs no class group."),
    thm("Proposition 4.2 (te Riele and Williams " + cite("trw") + ", after Bach " + cite("bach") + ")", "Assume the Extended Riemann Hypothesis. Let χ be a non-principal character modulo m, let B(x) be the product of q/(q − χ(q)) over the primes q < x, and for a positive integer T put a_{i} = (T + i) log(T + i) / S, where S is the sum of (T + j) log(T + j) over 0 ≤ j < T. Then the weighted mean of log B(T), …, log B(2T − 1) with weights a_{i} differs from log L(1, χ) by less than A(T, m) = c(m)G(T) + H(T), where c(m) = (2/3)(log m + 5/3) and G, H are the explicit functions given in " + cite("trw") + ", p. 105. Both are of order T^{−1/2}/log T."),
    p("Applied to χ_{D} with m = |D|, and combined with (" + en("cert") + "), this turns the primes below 2T into an interval for C(D). We took T = 5 × 10^{8}, using the " + fmt(BACH.primes_used) + " odd primes below 10^{9}. Two checks were fixed in advance. First, our evaluation of A(T, m) reproduces the four values printed in " + cite("trw") + ", Table 1 (3.5820, 0.6450, 0.2224, 0.7136). Second, for the four discriminants of Table " + tn("cert") + " the interval contains the value obtained from the class number (Table " + tn("bach") + ")."),
    ...tbl("bach", "Intervals for C(D) under ERH from Proposition 4.2 with T = 5 × 10^{8}.", ["A", "Lower end", "Upper end", "Half-width", "From the class number"],
      [...BACH.known.map((r) => [r.A, r.C_low.toFixed(6), r.C_high.toFixed(6), (100 * r.bound_on_log).toFixed(3) + "%", String(r.exact_from_class_number)]),
        ["A_{69}", b69.C_low.toFixed(5), b69.C_high.toFixed(5), (100 * b69.bound_on_log).toFixed(3) + "%", "not computed"],
        ["A_{182}", BACH.a182.C_low.toFixed(5), BACH.a182.C_high.toFixed(5), (100 * BACH.a182.bound_on_log).toFixed(3) + "%", "out of reach"]], [1.6, 0.9, 0.9, 0.8, 1.2]),
    worked("For A_{69} the weighted mean over the primes below 10^{9} gives C(D) = " + ((b69.C_low + b69.C_high) / 2).toFixed(4) + ", and the bound allows an error of at most " + (100 * (b69.C_high - b69.C_low) / (b69.C_high + b69.C_low)).toFixed(3) + "% either way, which is " + ((b69.C_high - b69.C_low) / 2).toFixed(4) + ". So C(D) lies between " + b69.C_low.toFixed(4) + " and " + b69.C_high.toFixed(4) + ". The published record, 5.6573, is below the whole of that range."),
    p("For A_{69} the whole interval lies above 5.65726388. So, under ERH, the polynomial n² + n + A_{69} has a larger constant than any polynomial n² + n + A for which a value has been published, as far as our literature searches found. The exact value still requires the class number. The published records are conditional on the same hypothesis, through the verification of their class numbers."),
  ] : []),
  ...tbl("jw", "The values of Jacobson and Williams " + cite("jw") + ", read from their paper.", ["Result", "C(D)", "Digits of D"], [
    ["Largest overall, negative A (their Table 6.3)", "5.65726388", "72"],
    ["Largest for positive A (Table 6.2)", "5.53388912", "70"],
    ["Other positive A (Table 5.4)", "5.48239469, 5.46609410, 5.41351382", "59, 40, 70"],
    ["Positive A (Tables 5.4, 5.5)", "5.24106505, 5.07451231", "30"],
    ["Best of their exhaustive search", "5.3670819", "20"],
  ], [2, 1.6, 0.8]),
  p("Their exhaustive search covered the positive A below 5 × 10^{18} that dodge every prime up to 199. The fifteen values above 5.36708 found by our level-53 sweep all have A > 7.6 × 10^{18}, outside that range. Our certified 5.4415815 lies above their values for discriminants of 20 and 30 digits and below their 40-digit value. " + (BACH ? "By Proposition 4.2 our 69-digit polynomial exceeds both of their 70-digit values, conditionally on ERH. We regard this as a claim awaiting independent verification." : "Our 69-digit 5.84198 is above both of their 70-digit values, but it is uncertified and we make no claim of a record.") + ""),

  // ---------- 6 ----------
  sec("5. Woven polynomials"),
  plain("A quadratic n² + n + A lets some primes divide its values and blocks the rest; on average it blocks half of all primes. A woven polynomial combines several quadratics into one longer formula in such a way that a prime can divide its values only if it gets past every one of the quadratics. With two quadratics about a quarter of the primes can get through, with three an eighth and with four a sixteenth. The constants are then chosen so that the small primes that get past one quadratic are blocked by another, which leaves no small prime able to divide any value."),
  sub("5.1. A sextic from a quadratic and a cubic"),
  p("Let g be the Shanks cubic with parameter a and let β, β′ be the roots of y² + y + A. The polynomial F(n) = g(n − β) g(n − β′) has integer coefficients and degree 6, and its roots are the sums of a root of g and a root of y² + y + A. A prime can divide a value of F only if both factors have a root modulo that prime. The best of 10^{7} parameter pairs was a = 1929, A = 587, with measured richness 11.57 at about 27 digits, against 11.48 for the best quintic at the same effort. In 9 of 1,515 pairs (F, p) examined, two of the six sums coincide modulo p and ω(p) = 5 instead of 6."),
  sub("5.2. Definition"),
  thm("Definition 5.1", "Let A_{1}, …, A_{k} be integers and m_{1} = 1, m_{2}, …, m_{k} positive integers. Let β_{i}, β_{i}′ be the roots of y² + y + A_{i}. The woven polynomial with constants (A_{i}) and multipliers (m_{i}) is"),
  eq("woven", [mr("F(x) = ∏ ( x − ("), msub("m", "1"), msub("b", "1"), mr(" + "), msub("m", "2"), msub("b", "2"), mr(" + ⋯ + "), msub("m", "k"), msub("b", "k"), mr(") ),")]),
  p("the product being over the 2^{k} choices of b_{i} ∈ {β_{i}, β_{i}′}."),
  p("F is monic of degree 2^{k} with integer coefficients. It is computed by repeated resultants: F_{1}(x) = x² + x + A_{1} and F_{j}(x) = Res_{y}( F_{j−1}(x − m_{j} y), y² + y + A_{j} ). Put D_{i} = 1 − 4A_{i} and K = Q(√D_{1}, …, √D_{k}). We always assume that F is irreducible; this was verified for every polynomial used. Then K has degree 2^{k}, it is the root field of F, and its Galois group is (Z/2)^{k}."),
  rem("Remark (Swinnerton-Dyer polynomials)", "The roots of F are x = −M/2 + (±m_{1}√D_{1} ± ⋯ ± m_{k}√D_{k})/2 with M = m_{1} + ⋯ + m_{k}. So y = 2x + M is a root of the minimal polynomial G of the signed sum ±m_{1}√D_{1} ± ⋯ ± m_{k}√D_{k}, and F(x) = 2^{−2^{k}}G(2x + M). Polynomials of this kind, the minimal polynomials of signed sums of square roots, are the generalised Swinnerton-Dyer polynomials " + cite("berl") + ". The classical ones use √p for the first k primes p and are known as polynomials that are irreducible over Q yet split into linear and quadratic factors modulo every prime; Proposition 5.2 is the same phenomenon seen from the side of prime values. An outside review pointed this out; our literature searches had missed the name. The construction is therefore not new. What this report adds is its use for large Bateman–Horn constants, the covering search of Section 5.3, the class-number formula (" + en("wovenL") + ") and the examples."),
  thm("Proposition 5.2", "Let F be an irreducible woven polynomial and p a prime not dividing the discriminant of F. Then ω(p) = 2^{k} if every D_{i} is a square modulo p, and ω(p) = 0 otherwise."),
  proof("K is Galois over Q and is generated by any root of F. For p not dividing disc(F), the irreducible factors of F modulo p all have degree equal to the residue degree of p in K. Hence F has a root modulo p if and only if p splits completely in K, in which case it has 2^{k} roots. Finally p splits completely in K if and only if it splits in every Q(√D_{i})."),
  p("So a prime divides a value of F only if it gets past all k quadratics. The primes dividing disc(F) but unramified in K (where two roots coincide modulo p) are exceptions to the clean statement. Throughout, scores are computed from the exact ω(p), so these primes are treated correctly."),
  rem("Example", "Weave n² + n + 41 with n² + n + " + EX.toy_a2 + " (multipliers 1, 1). The result is F(n) = n⁴ + " + EX.toy_woven[1] + "n³ + " + EX.toy_woven[2] + "n² + " + EX.toy_woven[3] + "n + " + EX.toy_woven[4] + ". The first quadratic lets through the primes " + EX.toy_get_past.first.join(", ") + ", …; the second lets through " + EX.toy_get_past.second.join(", ") + ", …. The smallest primes that get past both, and so can divide a value of F, are " + EX.toy_first_roots.slice(0, 4).join(", ") + ", …. Its richness is " + EX.toy_richness.toFixed(2) + ", and " + EX.toy_prime_count_100 + " of the values F(0), …, F(99) are prime; the first four are " + EX.toy_values.map((v) => fmt(v)).join(", ") + ". The second constant was chosen, among even numbers below 3,000, to make the least such prime as large as possible: this is step (2) of Algorithm 5.5 in miniature. (The second constant is even because otherwise both quadratics have the same roots modulo 2 and every value of F is even.)"),
  worked("For two quadratics with multipliers 1, 1 the resultant has a closed form: F(x) = ((x + 1)² − (D_{1} + D_{2})/4)² − D_{1}D_{2}/4. With A_{1} = 41 and A_{2} = 694 we have D_{1} = −163 and D_{2} = −2775, so (D_{1} + D_{2})/4 = −734.5 and D_{1}D_{2}/4 = 113,081.25, and F(x) = ((x + 1)² + 734.5)² − 113,081.25. At x = 0 this is 735.5² − 113,081.25 = 540,960.25 − 113,081.25 = 427,879, and at x = 1 it is 738.5² − 113,081.25 = 432,301: the first two values quoted in the example."),
  thm("Proposition 5.3", "Let F be an irreducible woven polynomial. Let d run over the 2^{k} − 1 fundamental discriminants of the quadratic subfields of K, that is, of the fields Q(√D_{S}) where D_{S} is the product of the D_{i} over a non-empty subset S. Then"),
  eq("wovenL", [mr("C(F) = "), msub("∏", "d"), mr(" "), mfrac("1", [mr("L(1, "), msub("χ", "d"), mr(")")]), mr(" · "), msub("∏", "p"), mr(" "),
    new MathFraction({ numerator: [mr("(1 − ω(p)/p) / (1 − 1/p)")], denominator: [msub("∏", "d"), mr(" (1 − "), msub("χ", "d"), mr("(p)/p)")] }), mr(",")]),
  p("and the product over p converges absolutely."),
  proof("The Dedekind zeta function of K is ζ(s) ∏_{d} L(s, χ_{d}), so it suffices to show that the p-th factor of the last product is 1 + O(p^{−2}). Let p be unramified with p ∤ disc(F). If p splits completely then ω(p) = 2^{k} and every χ_{d}(p) = 1, and, writing m = 2^{k}, the factor is (1 − m/p)(1 − 1/p)^{−m} = 1 + O(p^{−2}). Otherwise ω(p) = 0, and since the characters of a non-trivial Frobenius element sum to zero, the χ_{d}(p) sum to −1; the factor is then (1 − 1/p)^{−1} (1 + 1/p + O(p^{−2}))^{−1} = 1 + O(p^{−2}). The finitely many remaining primes do not affect convergence."),
  p("With L(1, χ_{d}) = π h/√|d| for d < 0 and 2hR/√d for d > 0 (h the class number, R the regulator), (" + en("wovenL") + ") reduces the certification of a woven polynomial to 2^{k} − 1 quadratic class group computations and a rapidly convergent product, which we take over p < 10^{6} with ω(p) from PARI's `polrootsmod`."),
  rem("Remark 5.4", "By Proposition 5.2, C(F) is large when no small prime splits completely in K. A woven polynomial with large richness is therefore an explicit multiquadratic field with a large least completely split prime. For such bounds see " + cite("fiori") + "."),
  sub("5.3. The covering search"),
  plain("The search works like plugging leaks. The first constant is a known rich one, and it lets a definite list of small primes through. The second constant is chosen, from millions of candidates, to block as many of those primes as possible. The third is chosen to block what the first two together still let through, and so on. Because a prime has to get past all the quadratics at once, each new constant only has to deal with the few primes that survived all the earlier ones."),
  rem("Algorithm 5.5", ""),
  ...steps([
    "Choose A_{1} from a short list of constants of rich quadratics.",
    "For j = 2, 3, …, k in turn: with A_{1}, …, A_{j−1} and the multipliers fixed, tabulate for each small prime p the exact root count of F_{j} modulo p as a function of A_{j} modulo p. Score every A_{j} in a range by these tables and keep the best. In effect A_{j} is chosen to dodge the primes that the earlier constants do not.",
    "Optionally re-tune: hold all constants but one fixed, and search that one again.",
    "For large ranges, search the last constant with Algorithm 3.1, using the root-count tables in place of Legendre symbols. Primes at which about half of the residues of A_{j} fail supply the two residue sets and the bit vectors; all other primes below 3,000 (6,000 for k = 4) are scored by table.",
  ]),
  sub("5.4. Results"),
  ...tbl("woven", "Woven polynomials. Score is the product to 10^{6} with exact root counts; measured richness is over n ≤ 300,000; the class-number value is (" + en("wovenL") + "). “CPU” rows searched each constant up to 10^{7}; “GPU” rows searched the last constant by Algorithm 3.1.", ["k (degree)", "Constants (multipliers)", "Score", "Measured", "Class-number value", "Digits", "No root below"], [
    ["2 (4), CPU", "247757, 9928954 (1, 1)", "11.315", "11.341", "11.3120", "14 to 18", "367"],
    ["3 (8), CPU", "247757, 9928954, 1350 (1, 1, 2)", "12.306", "12.280", "", "28 to 36", "347"],
    ["3 (8), CPU, re-tuned", "247757, 8869960, 9355837 (1, 1, 2)", "12.508", "12.480", "", "30 to 36", "1,051"],
    ["4 (16), CPU", "247757, 9928954, 1350, 669 (1, 1, 2, 6)", "13.317", "13.277", "", "56 to 72", "353"],
    ["2 (4), GPU", "247757, 25753675366636 (1, 1)", "12.274", "12.279", "12.2687", "27", "643"],
    ["3 (8), GPU", "247757, 9928954, 25953312847774 (1, 1, 2)", "13.968", "13.927", "13.9620", "57", "1,789"],
    ["3 (8), GPU", "247757, 9928954, 20077299627544233 (1, 1, 2)", "14.163", "14.221", "14.1473", "68", "1,439"],
    ["4 (16), GPU", "247757, 9928954, 25953312847774, 10225837932040 (1, 1, 2, 2)", "15.758", "15.799", "15.7698", "111", "4,507"],
  ], [1, 2.4, 0.6, 0.8, 0.8, 0.7, 0.7], { size: 16 }),
  p("The first polynomial of Table " + tn("woven") + " is n⁴ + 4n³ + 20353427n² + 40706846n + 93725595706231; of its first 300,000 values, 73,695 are prime. For the last polynomial, 18,646 of the first 300,000 values (of about 111 digits) are prime, roughly one in 16, where random integers of that size are prime about once in 255. The class numbers and regulators behind the fifth column are listed in Appendix B. The values 11.312 and 13.962 were also computed independently of our program during the literature check. The runners-up of each GPU search were certified as well and are smaller than the entries shown (15.740 and 15.718 for k = 4; 14.109 and 14.118 for k = 3)."),
  ...figure("size", "fig_size.png", 520, "Richness against the size of the values. Larger values make a large constant easier to reach, so comparisons are fair only at similar size."),
  rem("Remark 5.6 (counting prime values)", "By (" + en("bh") + ") the number of prime values with n ≤ x is asymptotically (C(F)/deg F) x/log x. For the 57-digit example this ratio is 13.96/8 = 1.75, against 11.31/2 = 5.66 for the record quadratic. Richness is the appropriate measure for one question only: the chance that a single value is prime, relative to a random integer of its size."),
  rem("Remark 5.7", "The constant A_{1} = 247757 was not found by our search: Q(√−991027) has class number 63 and appears in the table of fields with a large least split prime in " + cite("fiori") + "."),
  sub("5.5. Comparison with the literature"),
  p("As polynomials, woven polynomials are generalised Swinnerton-Dyer polynomials (Remark in Section 5.2), which these searches missed. Two independent searches of the literature (about 25 queries, with the papers that could be obtained read in full or in part) found no use of composita of quadratic fields to produce polynomials with large Bateman–Horn constants. The closest work found is listed in Table " + tn("lit") + ". A partial search of MathOverflow (questions tagged prime-numbers together with polynomials, algebraic-number-theory or computational-number-theory, filtered by title, with six threads read) found no larger constants and no description of this construction; the largest values mentioned there are a cubic of richness about 6.9 and unspecified quadratics “higher than 9”. Several monographs and math.stackexchange were not searched, so the construction may well be known."),
  ...tbl("lit", "Largest richness C(F) found in print for each degree, and ours.", ["Degree", "Largest published value found", "This report"], [
    ["2", "11.31 " + cite("jw") + ", certified", "" + (BACH ? `${(2 * b69.C_low).toFixed(2)} to ${(2 * b69.C_high).toFixed(2)} at 69 digits (ERH interval)` : "11.68 at 69 digits, not certified") + "; 10.88 certified"],
    ["3", "7.12 " + cite("oeis"), "11.85 (Shanks family), numerical"],
    ["4", "6.20 " + cite("rivin") + ", random search", "12.27 (woven), certified"],
    ["5", "none found", "12.80 (Lehmer family), numerical"],
    ["6", "none found", "11.57 (Section 5.1), numerical"],
    ["8", "none found", "14.15 (woven), certified"],
    ["16", "none found", "15.77 (woven), certified"],
  ], [0.5, 1.6, 1.9]),
  p("The published values for degrees 3 and 4 were not attempts at a maximum: one is a list of least constants, the other a random search. Polynomials of degree 3 to 6 with many consecutive prime values are studied in " + cite("dl") + ", which is a different objective. “Certified” for woven polynomials means computed by (" + en("wovenL") + ") under GRH."),

  // ---------- 7 ----------
  sec("6. Sieving and richness are one resource"),
  plain("A sieve crosses out the candidates that a small prime divides, before any expensive test is made. A rich formula has been designed so that small primes do not divide its values in the first place. These are the same service delivered in two ways, and paying for both does not double the benefit: once candidates from any source have been sieved to the same depth, they are equally likely to be prime. This section measures that. It is the reason the rest of the paper looks for speed in the arithmetic of the test and not in the choice of formula."),
  thm("Proposition 6.1 (Mertens)", "The integers with no prime factor below y have prime density e^{γ} log y (1 + o(1)) times that of all integers of the same size, as y → ∞ with log y small compared with the logarithm of the integers concerned."),
  p("The values are 12.3, 16.4, 20.5 and 24.6 for y = 10^{3}, 10^{4}, 10^{5} and 10^{6}. A polynomial of richness C therefore delivers candidates of the quality of integers sieved to about exp(C e^{−γ}), and sieving its values to a bound y above that level should bring it to the same density as any other source sieved to y. Table " + tn("sieve") + " and Figure " + fn("sieve") + " confirm this."),
  worked("Mertens' rule in numbers: candidates with no prime factor below y are 1.781 × ln y times as likely to be prime as ordinary numbers, where 1.781 = e^{γ}. For y = 100,000 we have ln y = 11.51, and the factor is 20.5. For y = 10^{9} it is 1.781 × 20.72 = 36.9. Read backwards, a formula of richness C is as good as ordinary numbers sieved to e^{C/1.781}. The record quadratic (11.31) corresponds to a sieve to about 570, and our richest woven polynomial (15.77) to a sieve to about 7,000. A sieve to 100,000 costs almost nothing, which is why every source ends near 20.5."),
  sub("6.1. Two ways to sieve"),
  p("Let F be a polynomial and suppose that for each sieving prime p the roots of F modulo p are known. A value F(n) is divisible by p exactly when n is congruent to one of those roots. There are two ways to use this."),
  rem("Algorithm 6.2 (candidate by candidate)", "For each n in the batch, run through the sieving primes and discard n as soon as n mod p is a root. The work is proportional to (number of candidates) × (number of primes). One GPU thread handles one n. This is the sieve of Section 7.1; it stops paying at bounds of 10^{5} to 10^{6}."),
  rem("Algorithm 6.3 (prime by prime)", "For each sieving prime p and each root r, mark n = r, r + p, r + 2p, … within the block. The work is proportional to the sum of (block length)/p over the primes that actually land in the block, which grows only like log log of the bound. One GPU thread handles one prime. This is the Sieve of Eratosthenes applied to the values of F, and is the sieve of Section 7.4."),
  rem("Example", "Take F(n) = " + EX.sieve_poly + " for n = 0, …, 39. It dodges " + EX.sieve_dodged.join(", ") + ". The sieving primes below 40 are " + EX.sieve_primes.map((x) => x[0] + " (roots " + x[1].join(", ") + ")").join("; ") + ". Marking the n congruent to a root, other than those where the value is the prime itself, removes " + EX.sieve_struck + " of the 40 values (Figure " + fn("sievedemo") + "). The " + EX.sieve_survivors.length + " survivors are all prime, because every value is below 41²."),
  ...figure("sievedemo", "fig_sievedemo.png", 520, "Algorithm 6.3 on n² + n + 11 for n = 0 to 39. Orange: the values each prime strikes out. Green: the survivors, here all prime."),
  sub("6.2. Measurements"),
  ...tbl("sieve", "Richness of the candidates that reach the primality test, measured on the GPU (plain odd numbers on the CPU).", ["Source", "Digits", "No sieve", "Sieve to 10^{3}", "Sieve to 10^{4}", "Sieve to 10^{5}"], [
    ["Consecutive odd integers", "97", "1.90", "11.77", "16.72", "19.22"],
    ["Roof formula (Section 7.2)", "97", "7.18", "12.59", "16.49", "20.63"],
    ["n² + n + A", "97", "10.33", "12.40", "16.51", "20.65"],
    ["Woven, k = 2", "about 35", "11.77", "12.91", "16.78", "21.29"],
    ["Woven, k = 3", "68", "14.20", "14.19", "16.47", "20.59"],
    ["Woven, k = 4", "116", "15.83", "15.83", "16.61", "20.64"],
  ], [1.7, 0.7, 0.7, 0.9, 0.9, 0.9]),
  ...figure("sieve", "fig_sieve.png", 500, "The data of Table " + tn("sieve") + ". All sources converge."),
  ...tbl("sievespeed", "Primes per second on the GPU with and without a sieve.", ["Source", "No sieve", "Best", "At sieve bound", "Gain"], [
    ["Roof formula, 97 digits", "2,071,603", "3,884,882", "10^{4}", "1.9"],
    ["n² + n + A, 97 digits", "1,064,986", "1,604,221", "10^{4}", "1.5"],
    ["Woven, k = 2, 35 digits", "35,994,349", "35,994,349", "none", "none"],
    ["Woven, k = 3, 68 digits", "4,748,639", "5,417,225", "10^{4}", "1.14"],
    ["Woven, k = 4, 116 digits", "432,506", "502,603", "10^{5}", "1.16"],
  ], [1.7, 1, 1, 0.9, 0.6]),
  p("The same conclusion was reached on the CPU with every overhead included in the timing. Using one Fermat test for all methods, at sizes from 19 to 300 digits, “polynomial plus sieve” produced primes at 0.95 to 1.10 times the rate of “consecutive odd integers plus sieve”, and a polynomial with no sieve at about half that rate. A prime-rich polynomial is thus a sieve performed in advance. It does not raise the yield per primality test, and any gain in speed must come from the cost of the test itself."),

  // ---------- 8 ----------
  sec("7. Primality testing on a GPU"),
  sub("7.1. A Fermat test in Montgomery form"),
  plain("To decide whether a large number N is prime, the program computes the power 2^{N−1} and looks at the remainder on division by N. A theorem of Fermat says that if N is prime the remainder is always 1. So a remainder other than 1 proves that N is composite, and a remainder of 1 makes N a “probable prime”: composite numbers that pass are extremely rare at these sizes, but the test alone is not a proof. The power is reached by squaring over and over, about 3.3 squarings for each decimal digit of N, and after each squaring only the remainder is kept. Nearly all the running time of every GPU program in this section goes into those squarings."),
  worked("For N = 13: 2³ = 8, then 2⁶ = 8² = 64 = 4·13 + 12, then 2^{12} = 12² = 144 = 11·13 + 1. The remainder is 1, as it must be for a prime. For N = 15: 2⁴ = 16 leaves remainder 1, so 2^{12} also leaves 1, and 2^{14} = 2^{12}·4 leaves 4. The remainder is not 1, so 15 is composite, and this was found without looking for a factor."),
  p("We test 2^{N−1} ≡ 1 (mod N) by left-to-right binary exponentiation in Montgomery form " + cite("mont") + ". Numbers are arrays of 32-bit limbs, and products use the coarsely integrated operand scanning method " + cite("kak") + ". The number of limbs is fixed when the kernel is compiled, one kernel per size, up to 1,088 bits. One GPU thread tests one candidate. Candidates are n² + n + A with A built for the requested size by the rule of Remark 3.2; a GPU sieve removes the n that are roots modulo further primes, with the sieve bound chosen by a short timing run. Verdicts agreed with Python's `pow` on 20,000 of 20,000 candidates at 100 and at 300 digits, and all sampled outputs (300 per size) pass PARI's BPSW test."),
  ...tbl("factory", "Probable primes per second from n² + n + A.", ["Digits", "GPU, primes per second", "GPU, tests per second", "Sieve bound", "One CPU core (Python)", "Ratio"], [
    ["19", "131,278,121", "4.66 × 10^{8}", "10^{3}", "64,256", "2,043"],
    ["31", "66,239,567", "3.72 × 10^{8}", "10^{3}", "22,306", "2,970"],
    ["69", "5,934,487", "5.7 × 10^{7}", "10^{4}", "2,569", "2,310"],
    ["100", "1,782,117", "2.5 × 10^{7}", "10^{4}", "725", "2,457"],
    ["182", "190,404", "3.9 × 10^{6}", "10^{5}", "95", "1,994"],
    ["300", "24,433", "8.2 × 10^{5}", "10^{5}", "17", "1,400"],
  ], [0.6, 1.2, 1.1, 0.8, 1.2, 0.6]),
  rem("Remark 7.1 (the baseline)", "The CPU column is one core of interpreted Python with the same test and a tuned sieve. The same test in PARI on one core is 4.5, 5.9 and 3.8 times faster than Python at 31, 100 and 300 digits. A well-written program on all 12 threads would thus be about 30 to 50 times our baseline, leaving the GPU ahead by a factor of roughly 45 to 80. This is an estimate from two measurements; Section 7.12 gives a direct comparison."),
  sub("7.2. The roof formula"),
  plain("Each step of the test is a squaring followed by a remainder, and for ordinary numbers the remainder costs about as much as the squaring. The roof formula removes most of that cost by taking numbers just below a power of two, N = 2^{b} − c with c small. For such N the power 2^{b} leaves the remainder c, so the upper half of a product can be folded down onto the lower half: multiply it by the small number c and add. The offset c is itself a quadratic n² + n + A, chosen so that no prime up to 43 divides N, and a sieve removes the candidates that have a slightly larger factor. The example below Definition 7.2 carries out one fold by hand."),
  thm("Definition 7.2", "For b = 32·L and an integer A with 0 < A < 2^{61}, the roof formula is"),
  eq("roof", [mr("N(n) = "), msup("2", "b"), mr(" − c(n),      c(n) = "), msup("n", "2"), mr(" + n + A,      1 ≤ n < "), msup("2", "31"), mr(".")]),
  p("Since 2^{b} ≡ c (mod N), a double-length product H·2^{b} + T reduces to H·c + T. As c < 2^{63}, this costs two 32-bit multiplications per limb, where Montgomery reduction costs L. Such moduli are standard in cryptography " + cite("solinas") + ". The constant A is chosen by the Chinese remainder theorem so that n² + n + (A − 2^{b}) has no root modulo any prime up to 43, the most that the bound on A allows; the sieve of Section 7.1 does the rest. The test is a base-3 Fermat test."),
  rem("Example", "Take b = " + EX.fold.b + " and c = " + EX.fold.c + ", so N = 2^{16} − 15 = " + fmt(EX.fold.N) + ", a prime. To square x = " + fmt(EX.fold.x) + " modulo N: x² = " + fmt(EX.fold.square) + " = " + fmt(EX.fold.H) + "·2^{16} + " + fmt(EX.fold.L) + ". Replacing 2^{16} by 15 gives " + fmt(EX.fold.H) + "·15 + " + fmt(EX.fold.L) + " = " + fmt(EX.fold.after1) + " = " + EX.fold.H2 + "·2^{16} + " + fmt(EX.fold.L2) + ", and once more " + EX.fold.H2 + "·15 + " + fmt(EX.fold.L2) + " = " + fmt(EX.fold.after2) + ", which is x² mod N. No division by N was needed. In the program the same step acts on 32-bit limbs."),
  ...tbl("roof", "The roof formula against n² + n + A on the same GPU.", ["Digits", "Roof, primes per second", "n² + n + A, primes per second", "Ratio", "Tests per second, roof and n² + n + A"], [
    ["78", "7,898,704", "3,830,125", "2.06", "1.12 × 10^{8} and 4.2 × 10^{7}"],
    ["106", "2,909,426", "1,365,197", "2.13", "4.3 × 10^{7} and 2.0 × 10^{7}"],
    ["184", "229,843", "157,373", "1.46", "4.7 × 10^{6} and 3.2 × 10^{6}"],
    ["309", "34,703", "22,768", "1.52", "1.2 × 10^{6} and 0.8 × 10^{6}"],
  ], [0.6, 1.2, 1.4, 0.6, 1.8]),
  p("Verdicts agreed with Python on 20,000 of 20,000 candidates at 78, 116 and 309 digits. The criterion fixed in advance was a ratio of at least 1.5 at every size from 100 digits; it was missed at 184 digits."),
  ...(T ? [
    p("__At 1,002 digits__ (L = 104) the program produces " + fmt(roofT.primes_per_second) + " probable primes per second (" + fmt(roofT.tests_per_second) + " tests per second, sieve bound 10^{6}). Verdicts agreed with Python on 2,000 of 2,000 unsieved candidates and on 3,000 of 3,000 candidates sieved to 10^{5}, of which 23 were prime. PARI's `isprime` proved " + T["22A"].proved + " of " + T["22A"].proof_attempts + " sampled outputs prime. The largest is 2^{3328} − 48018522323314757."),
    p("The squaring routine matters at this size. Up to about 600 digits it is fastest to multiply one row at a time, folding the two overflow limbs after each row, so that the working array has L + 2 limbs. Beyond that a column-wise squaring that forms each cross product once and folds in a single pass is faster (Table " + tn("sqr") + "). The program switches at L = 72. The criterion fixed in advance, a gain of 15% at 309 digits, failed."),
    ...tbl("sqr", "Two squaring routines for the roof formula (tests per second).", ["Digits", "Row at a time", "Column-wise", "Ratio"],
      T["22C"].map((r) => [fmt(r.digits), fmt(r.row_tests_per_second), fmt(r.shortcut_tests_per_second), r.ratio.toFixed(2)]), [1, 1.4, 1.4, 0.8]),
  ] : []),
  sub("7.3. Larger sizes, and a first FFT squaring"),
  plain("Two things change when the numbers pass about a thousand digits. A whole test takes too long for one uninterrupted run on the graphics card, so it is cut into slices of a few dozen squarings each. And the school method of squaring, which multiplies every digit by every digit and so takes four times as long when the number is twice as long, becomes the bottleneck. This section records a first attempt at a faster method, the FFT with decimal arithmetic. It gave correct answers but was slower. The two methods that worked are in Sections 7.4 and 7.9."),
  ...(bigRows ? [
    p("Beyond about 1,000 digits a whole test no longer fits in one GPU launch of acceptable length, so the test is run in slices: each launch performs a few dozen squarings for every candidate and leaves the residues in GPU memory. Table " + tn("big") + " gives the rates with the column-wise squaring and a sieve to 10^{6}. Before the run we wrote down the rates implied by cubic growth of the cost from 1,002 digits (3,000, 190 and 24 tests per second) and a guess of 2,000, 100 and 8."),
    ...tbl("big", "The roof formula at larger sizes.", ["Digits", "Candidates", "Seconds", "Tests per second", "Probable primes", "Agreement with Python, first 200 verdicts", "GPU primes confirmed by Python"],
      bigRows.map((x) => [fmt(x.digits), fmt(x.tested), fmt(x.seconds), fmt(x.tests_per_second, x.tests_per_second < 100 ? 1 : 0), String(x.primes),
        `${200 - x.verdict_mismatches} of 200`, `${x.prime_verdicts_confirmed} of ${x.prime_verdicts_checked}`]), [0.7, 0.9, 0.7, 0.8, 0.8, 1.3, 1.1]),
    ...(DATA.check_big && DATA.check_big.rows.length === 2 ? [p("Because so few of the 200 verdicts compared with Python at each size were primes, a second check was made after the run: all "
      + fmt(DATA.check_big.rows[0].candidates_rechecked) + " candidates at 5,010 digits and the first " + fmt(DATA.check_big.rows[1].candidates_rechecked)
      + " at 10,019 digits were tested again on the CPU with PARI. PARI found " + DATA.check_big.rows[0].cpu_primes + " and " + DATA.check_big.rows[1].cpu_primes
      + " probable primes; the GPU had reported " + DATA.check_big.rows[0].gpu_primes_in_range + " and " + DATA.check_big.rows[1].gpu_primes_in_range
      + " of them, missed " + (DATA.check_big.rows[0].missed_by_gpu + DATA.check_big.rows[1].missed_by_gpu) + " and reported "
      + (DATA.check_big.rows[0].extra_on_gpu + DATA.check_big.rows[1].extra_on_gpu) + " that PARI rejected.")] : []),
    ...(big10k.primes ? [p("The " + big10k.primes + " probable prime" + (big10k.primes > 1 ? "s" : "") + " of 10,019 digits " + (big10k.primes > 1 ? "are" : "is") + " listed in Appendix A" + (big10k.bpsw === true ? "; the first passes PARI's BPSW test" : "") + ". We cannot prove primality at this size with the tools used here.")] : []),
    p("We also wrote a first FFT squaring for these moduli. Numbers are held as balanced digits in base 2^{16}, many candidates to an array. A squaring is a real FFT of twice the length in double precision, a pointwise square, the inverse transform and rounding, followed by the fold 2^{b} ≡ c (applied twice) and a fixed number of parallel carry passes. It is exact: it agreed with Python on 200 of 200 random squarings at each size, and after 23 consecutive squarings."),
    ...tbl("fft", "Cost of one modular squaring per candidate, in microseconds.", ["Digits", "FFT length", "Batch", "FFT", "Schoolbook (Table " + tn("big") + ")", "Schoolbook / FFT", "Largest rounding error"],
      bigRows.map((x) => [fmt(x.digits), fmt(x.fft_length), fmt(x.fft_batch), x.fft_us_per_squaring.toFixed(2), x.schoolbook_us_per_squaring.toFixed(3),
        x.fft_over_schoolbook.toFixed(3), x.fft_max_rounding_error.toExponential(1).replace("e-", " × 10^{−") + "}"]), [0.7, 0.8, 0.7, 0.7, 1.2, 1, 1]),
    p("The FFT version is slower at all three sizes, as predicted, although its disadvantage shrinks as the size grows. It is a prototype made of about forty array operations per squaring; a single kernel would be several times faster, which would still leave the crossover above 10,000 digits on this hardware. For larger primes the natural next step is a sub-quadratic method in integer arithmetic (Karatsuba squaring, or a number-theoretic transform) together with a much deeper sieve."),
  ] : [p("Not yet run.")]),

  sub("7.4. A deeper sieve and Karatsuba squaring"),
  plain("Two improvements. First, the sieve was rebuilt to work as the ancient Sieve of Eratosthenes does. The old sieve asked of each candidate whether any small prime divides it. In the new one each prime walks along the list and strikes out its own multiples, which makes very deep sieving almost free; it uses all 51 million primes below a billion. Second, the squaring uses a trick found by Karatsuba: split the number into two halves and obtain the square from three squarings of half the length, then apply the same trick to each half."),
  ...(DEEP ? [
    p("The sieve of Section 7.1 is Algorithm 6.2: it tests every candidate against every sieving prime, so its cost is proportional to the product of the two counts, and bounds beyond 10^{5} or 10^{6} do not pay. We replaced it by Algorithm 6.3. The 50,847,533 odd primes below 10^{9} are generated once. For a given A, one GPU thread per prime p computes the roots of n² + n + (A − 2^{b}) modulo p, using Tonelli–Shanks for the square root; and for each block of 2^{24} values of n, one thread per prime marks the n in the block that are congruent to a root. A prime near 10^{9} meets a block about once in thirty blocks, so the cost per block is almost independent of the bound. By Proposition 6.1 the density of primes among the survivors rises from 20.5 (bound 10^{5}) or 24.6 (10^{6}) to 36.9 (10^{9})."),
    p("__Checks.__ With the bound set to 10^{5} the new sieve leaves exactly the candidates the old one leaves (378,563 of 2^{20}). For 2,000 primes with roots the computed roots were verified directly, and for 2,000 primes without roots the discriminant was confirmed to be a non-residue. At 309 digits and n ≤ 2^{20}, the runs sieved to 10^{9} and to 10^{5} found the same 10,917 probable primes."),
    ...tbl("deep", "The roof formula with the old and the new sieve (probable primes per second; best bound in brackets).", ["Digits", "Old sieve", "Deep sieve", "Ratio", "Primes per 1,000 tests, old and deep"],
      DEEP.rows.map((r) => [fmt(r.digits), `${fmt(r.old_primes_per_second)} (${r.old_sieve_to.toExponential(0).replace("e+", " × 10^{").replace("1 × ", "") + "}"})`,
        `${fmt(r.deep_primes_per_second)} (${r.deep_sieve_to.toExponential(0).replace("e+", " × 10^{").replace("1 × ", "") + "}"})`, r.ratio.toFixed(2),
        `${r.old_primes_per_1000_tests.toFixed(1)} and ${r.deep_primes_per_1000_tests.toFixed(1)}`]), [0.6, 1.3, 1.4, 0.6, 1.5]),
    ...figure("sievegain", "fig_sievegain.png", 460, "Probable primes found per 1,000 primality tests with the old sieve and with the sieve to 10^{9}."),
    p("The criterion fixed in advance was a ratio of at least 1.3 at 309 and at 1,002 digits; it was met. At 1,002 digits the three-second tuning run selected the bound 10^{8}, and the measured ratio is probably an underestimate of what 10^{9} gives."),
  ] : []),
  ...(KARA ? [
    p("For squaring we added Karatsuba's method " + cite("kara") + " on top of the column-wise routine. Writing x = x_{1}B + x_{0} with halves of equal length, x² = x_{1}²B² + ((x_{0} + x_{1})² − x_{0}² − x_{1}²)B + x_{0}², which needs three squarings of half length. The splitting is repeated while the length is even and exceeds a threshold, fixed at " + KARA.rows[0].base + " limbs by a timing run at 5,010 digits. The recursion is expressed with C++ templates, so that every array length is known when the kernel is compiled. The reduction and the slicing of Section 7.3 are unchanged."),
    worked("To square 47, split it as x_{1} = 4 and x_{0} = 7. Three small squarings are needed: 4² = 16, 7² = 49 and (4 + 7)² = 121. The middle term is 121 − 16 − 49 = 56, and 47² = 16·100 + 56·10 + 49 = 2,209. The school method would need four products of single digits. Used once, the trick replaces four by three; used again on each half, and again, a number eight times as long costs 27 times as much and not 64."),
    ...tbl("kara", "Column-wise squaring alone and with Karatsuba (tests per second, sieve to 10^{6}).", ["Digits", "Candidates", "Column-wise", "With Karatsuba", "Ratio", "Verdicts that differ", "PARI check"],
      KARA.rows.map((r) => [fmt(r.digits), fmt(r.candidates), fmt(r.old_tests_per_second, 1), fmt(r.kara_tests_per_second, 1), r.ratio.toFixed(2),
        `${r.verdict_mismatches} of ${fmt(r.candidates)}`, r.pari_checked ? `${r.pari_mismatches} mismatches in ${fmt(r.pari_checked)}` : "not run"]), [0.7, 0.9, 0.9, 1, 0.6, 1.1, 1.3]),
    p("The criterion fixed in advance was a ratio of at least 1.3 at 5,010 and at 10,019 digits; " + (KARA["26B"] ? "it was met." : "it failed.")),
  ] : []),
  ...(KFIND ? [p("With both changes the program tested " + fmt(KFIND.tested) + " candidates of 10,019 digits in " + fmt(KFIND.seconds) + " seconds (" + KFIND.tests_per_second.toFixed(1) + " per second) and found " + KFIND.primes + " probable primes, one every " + fmt(KFIND.seconds_per_prime) + " seconds, against one every 158 seconds in Table " + tn("big") + ". PARI confirmed " + KFIND.pari_confirmed + " of the " + KFIND.primes + " by a separate Fermat test.")] : []),
  ...figure("speed", "fig_speed.png", 500, "Primes per second against size for three of the methods (logarithmic axes), as measured in Tables " + tn("factory") + " and " + tn("roof") + ", before the deep sieve."),
  ...figure("progress", "fig_progress.png", 520, "Rate of production of primes of about 300 digits at four stages of the project. The first bar is one core of interpreted Python (Remark 7.1)."),
  sub("7.5. A variant of the roof formula with proven primes"),
  plain("The primes of the roof formula are probable primes. A small change of shape makes them provable at no extra cost. The numbers N = 2^{b} − n·2^{a} + 1 have the property that N − 1 is divisible by a very high power of two, and for such numbers a theorem of Proth (1878) applies: compute the remainder of 3^{(N−1)/2} on division by N. If it is N − 1 then N is prime, with certainty; if it is anything else N is composite. The calculation is as long as the ordinary test, and anyone can repeat it on an ordinary processor."),
  ...(PV ? [
    eq("proth", [mr("N(m) = "), msup("2", "b"), mr(" − 3m · "), msup("2", "a"), mr(" + 1,      b = 32·L,   a = 32·⌈L/2⌉,   1 ≤ 3m < "), msup("2", "63"), mr(".")]),
    thm("Proposition 7.3", "Let N be as in (" + en("proth") + "). Then N is prime if and only if 3^{(N−1)/2} ≡ −1 (mod N)."),
    proof("Write N − 1 = 2^{a} k with k = 2^{b−a} − 3m, so that 0 < k < 2^{a}. Suppose the congruence holds and let q be a prime factor of N. The order of 3 modulo q divides N − 1 but not (N − 1)/2, hence is divisible by 2^{a}, and so q ≡ 1 (mod 2^{a}). Thus q > 2^{a} > √N, and N is prime; this is Proth's theorem " + cite("proth") + ". Conversely, b and a are even, so N ≡ 2 (mod 3) and N ≡ 1 (mod 4); by quadratic reciprocity (3 | N) = (N | 3) = −1, and Euler's criterion gives the congruence when N is prime."),
    worked("With b = 8 and a = 4 the candidates are N = 257 − 16n with n a multiple of 3. For n = 9 we get N = 113, with N − 1 = 7·2⁴, and 3^{56} leaves the remainder 112 = N − 1 on division by 113; so 113 is prime. For n = 3 we get N = 209, and 3^{104} leaves the remainder 4, not 208; so 209 is composite (it is 11 × 19). The 30,209-digit prime of this section is the same calculation with b = 100,352, a = 50,176 and n = 126,231."),
    p("The test has the same length as a Fermat test, and here 2^{b} ≡ 3m·2^{a} − 1 (mod N), so that an overflow v above 2^{b} is folded by adding 3mv at limb ⌈L/2⌉ and subtracting v at limb 0. Verdicts agreed with Python on 20,000 of 20,000 candidates at 78, 116 and 309 digits, and on 5,000 more at each size with 3m near 2^{61}. PARI's `isprime` confirmed 300 of 300 sampled outputs at each size of Table " + tn("proth") + "."),
    ...tbl("proth", "Proven primes from (" + en("proth") + ") against probable primes from the roof formula.", ["Digits", "Proven primes per second", "Roof, probable primes per second", "Ratio", "Tests per second, proven and roof"],
      PV.map((x) => [String(x.digits), fmt(x.proven_primes_per_second), fmt(x.roof_primes_per_second), x.ratio.toFixed(2),
        `${(x.proven_tests_per_second / 1e6).toFixed(2)} × 10^{6} and ${(x.roof_tests_per_second / 1e6).toFixed(2)} × 10^{6}`]), [0.6, 1.3, 1.5, 0.6, 1.8]),
    p("The criterion fixed in advance was a ratio of at least 0.8 at every size; it failed. Part of the gap is implementation: at the two smaller sizes the roof formula uses a product-then-fold squaring that this variant lacks, and at 184 digits the variant ran more tests per second but its tuning run chose a shallower sieve. No further tuning was done. The rate is comparable to that of the Lucas–Lehmer–Riesel program of Appendix F.2."),
  ...(PB ? [
      p("__Large sizes.__ The program was later given the slicing of Section 7.3 and the sieve and Karatsuba squaring of Section 7.4 (`gpu_proven_big.py`). For this modulus the half of the square above 2^{b} is folded back in three passes, each of the form acc ← acc + (h·n)·2^{a} − h. At 10,019 digits (b = 33280, a = 16640) it ran " + PB.tests_per_second.toFixed(1) + " tests per second on a batch of " + fmt(PB.tested) + " candidates sieved to 10^{9}, as fast as the roof formula at that size (Table " + tn("kara") + "), and found " + PB.proven + " primes in " + fmt(PB.seconds) + " seconds: N = 2^{33280} − n·2^{16640} + 1 for n = " + PB.primes.map((x) => x.n).join(", ") + "."),
      p("These are proven primes, and the proof does not depend on the GPU program. For each N we checked that N = k·2^{a} + 1 with 0 < k < 2^{a}, and recomputed 3^{(N−1)/2} ≡ −1 (mod N) on the CPU with GMP and again with PARI; by Proposition 7.3 that is a proof. As a further check, PARI's general routine `isprime`, which uses a different criterion, also reports each of them prime."),
      ...(P30 ? [p("With all working storage moved from per-thread memory to ordinary GPU memory (private memory is kept only for pieces of at most 1,312 limbs) and with checkpoints, the same program found a proven prime of " + fmt(P30.digits) + " digits, " + P30.primes.filter((x) => x.proven)[0].form.replace(/\^(\d+)/g, "^{$1}") + ", after " + fmt(P30.tested) + " tests in " + fmt(P30.seconds / 60) + " minutes (" + P30.tests_per_second.toFixed(2) + " tests per second)" + (P30.proven > 1 ? "; the same batch contained a second, with n = " + P30.primes.filter((x) => x.proven)[1].n : "") + ". " + (P30.proven > 1 ? "Both were" : "It was") + " confirmed in the same way with GMP and PARI" + (P30.proven_by_pari_isprime === P30.proven ? ", and by PARI's `isprime`" : "") + ".")] : []),
    ] : []),
  ] : [p("Not yet run.")]),
  sub("7.6. Tuning at large sizes"),
      ...(PV && PB && TUNE && TGAIN ? (() => {
        const order = [[3136, 4096, 130, 1312], [3136, 4096, 196, 1568], [3136, 8192, 196, 1568], [3136, 16384, 196, 1568],
          [10496, 2048, 164, 1312], [10496, 4096, 130, 1312], [10496, 4096, 164, 1312], [10496, 4096, 328, 1312], [10496, 8192, 164, 1312], [10496, 12288, 164, 1312], [10496, 16384, 164, 1312]];
        const piece = (nl, t) => { let x = nl; while (x > t && x % 2 === 0) x /= 2; return x; };
        const rows = order.map((o) => [o, tuneRow(...o)]).filter((x) => x[1]);
        const k1 = tuneRow(10496, 4096, 130, 1312), k2 = tuneRow(10496, 4096, 164, 1312), b2 = tuneRow(10496, 8192, 164, 1312);
        return [
          plain("Before anything else was changed, the program's settings were measured one at a time and the best of each was kept. The method stayed the same.", "tuning"),
          p("Four parameters of the large-size program of Section 7.5 (`gpu_proven_big.py`) were then measured: the number of candidates tested at once, the size at which the Karatsuba recursion stops, the largest piece squared in per-thread memory, and the number of threads per block. Each setting was timed for 90 seconds in a process of its own; timings taken one after another in a single process disagreed by up to a factor of two at 101,108 digits, a setting that needs much per-thread memory slowing those measured after it. Table " + tn("tune") + " gives the rates." + (k1 && k2 && b2 ? " The batch size matters most: at 101,108 digits 8,192 candidates run " + (b2.tests_per_second / k2.tests_per_second).toFixed(2) + " times as many tests per second as 4,096, and 12,288 or 16,384 fewer again. Stopping the recursion at 164 limbs instead of 82 gave a further factor of " + (k2.tests_per_second / k1.tests_per_second).toFixed(2) + ". Threads per block made no measurable difference between 64 and 128, and 256 was slower." : "") + " With the settings adopted (8,192 candidates from 2,000 limbs up, recursion to at most 200 limbs, per-thread memory for at most 1,600 limbs) the rate at 101,108 digits rose from " + TGAIN.before.tests_per_second.toFixed(4) + " to " + TGAIN.after.tests_per_second.toFixed(4) + " tests per second, a factor of " + TGAIN.times.toFixed(2) + "; the program still agrees with PARI on 2,000 candidates and finds the same four primes at 10,019 digits."),
          ...tbl("tune", "Tuning of `gpu_proven_big.py`, 128 threads per block. The two piece sizes are those actually reached by halving the number of limbs.", ["Digits", "Candidates at once", "Recursion stops at (limbs)", "Per-thread memory up to (limbs)", "Tests per second", "Expected hours per prime"],
            rows.map(([o, r]) => [fmt(Math.floor(o[0] * 32 * Math.log10(2)) + 1), fmt(o[1]), String(piece(o[0], o[2])), fmt(piece(o[0], o[3])), r.tests_per_second.toFixed(4), r.expected_hours_per_prime.toFixed(1)]), [0.8, 1.0, 1.1, 1.2, 0.9, 1.0]),
        ];
      })() : [p("Not yet run.")]),
      ...(PV && PB && PRATE ? [p("At " + fmt(PRATE.digits) + " digits the measured rate is " + PRATE.tests_per_second.toFixed(3) + " tests per second (" + fmt(PRATE.batch) + " candidates at once), which with one prime in about " + fmt(1 / PRATE.chance_per_candidate) + " candidates gives an expected " + fmt(PRATE.expected_hours_per_prime) + " hours per prime" + (TR ? " (less with the deeper sieve of Section 7.7)" : "") + ". No such run has been made.")] : []),
  sub("7.7. Sieving to 10^{13}"),
      ...(PV && PB && TR ? (() => {
        const w = TR.worth["10496"], last = TR.stages[TR.stages.length - 1];
        const gain = (nl, to) => trWorth(nl, to).gain_one_batch.toFixed(2);
        return [
          plain("The sieve of Section 7.4 stops at a billion because it keeps its primes in memory. This one carries on to ten trillion, in two parts. A prime maker produces every prime in a slice of 134 million numbers, uses them and discards them. A striker then works out, for each prime p, the one position in every p consecutive candidates at which p divides the candidate, and strikes that candidate out. Each candidate removed saves a whole primality test.", "the deeper sieve"),
          p("The sieve of Section 7.4 stops at 10^{9} because its primes are stored. A second program (`gpu_trillion.py`) continues from there without storing them. The odd numbers of each interval of length 2^{27} are sieved on the GPU by the primes below √y and the survivors compacted; for each prime p so obtained, the residue m ≡ (2^{b−a} + 2^{−a})/3 (mod p) at which p divides N(m) is computed in Montgomery form with 64-bit words, at a cost of about 2 log_{2} a modular squarings, since multiplication and division by 2 are additions. A candidate at that residue is struck out and p is recorded against it."),
          p("Three checks were fixed in advance. The numbers of primes produced in (10^{9}, 10^{k}] equal π(10^{k}) − π(10^{9}) for k = 10, 11, 12, 13 (" + fmt(last.primes_so_far) + " for k = 13). For 60,000 survivors of the sieve to 10^{9} at each of 10,019, 30,209 and 101,108 digits, every strike (" + fmt(TR.sizes["1040"].struck) + ", " + fmt(TR.sizes["3136"].struck) + " and " + fmt(TR.sizes["10496"].struck) + " of them) was confirmed by reducing N modulo the recorded prime with GMP. The six primes found earlier survive. Table " + tn("trillion") + " gives the share of candidates removed, which follows the prediction 1 − ln 10^{9}/ln y of Mertens' theorem (Figure " + fn("deepshare") + "), and the cost. Almost all of the time is spent sieving for the primes: the residues for all " + (last.primes_so_far / 1e11).toFixed(2) + " × 10^{11} primes take " + fmt(last.sizes["10496"].seconds_residues) + " seconds."),
          ...tbl("trillion", "Sieving the candidates of `gpu_proven_big.py` beyond 10^{9}. Seconds are for one number size. The last three columns give the expected time per prime relative to the sieve to 10^{9}, counting the time of the deeper sieve and charging all of it to one batch (4,096 candidates at 10,019 digits, 8,192 at the other sizes); values below 1 mean the sieve costs more than it saves.",
            ["Sieved to y", "Primes used", "Seconds", "Removed at 101,108 digits", "1 − ln 10^{9}/ln y", "Gain at 10,019 digits", "Gain at 30,209", "Gain at 101,108"],
            TR.stages.map((s) => ["10^{" + (String(s.to).length - 1) + "}", fmt(s.primes_so_far), fmt(trSecs(s.to)), (100 * s.sizes["10496"].share).toFixed(2) + "%", (100 * s.sizes["10496"].predicted_share).toFixed(2) + "%", gain("1040", s.to), gain("3136", s.to), gain("10496", s.to)]),
            [0.6, 1.2, 0.6, 0.9, 0.9, 0.7, 0.7, 0.7]),
          ...figure("deepshare", "fig_deepshare.png", 500, "Share of the candidates removed by sieving from 10^{9} to y: measured on " + fmt(3 * TR.candidates) + " candidates (the three sizes together), and the prediction 1 − ln 10^{9}/ln y. Below each depth is the time taken for one number size."),
          worked("__Where a prime strikes.__ With b = 8 and a = 4 the candidates are N(m) = 257 − 48m. For p = 7 the rule gives m ≡ (2⁴ + 2^{−4})/3 (mod 7). Modulo 7, 2⁴ = 16 leaves 2, the inverse of 2 is 4, their sum is 6, and 6/3 = 2. So 7 divides N(m) whenever m leaves remainder 2 on division by 7; indeed N(2) = 161 = 7 × 23. __How much a deeper sieve removes.__ Going from 10^{9} to 10^{13} leaves the fraction ln 10^{9}/ln 10^{13} = 9/13 of the candidates, so it removes 4/13 = 30.8%; the measured share at 101,108 digits is " + (100 * trStage(1e13).sizes["10496"].share).toFixed(1) + "%. __Whether it pays.__ The last step, from 10^{12} to 10^{13}, takes " + ((trSecs(1e13) - trSecs(1e12)) / 60).toFixed(0) + " minutes and removes 1 − 12/13 = 7.7% of what is left. At 101,108 digits a batch of 8,192 tests took " + (8192 / w.tests_per_second / 3600).toFixed(1) + " hours with Karatsuba squaring, and 7.7% of that is " + (0.0769 * 8192 / w.tests_per_second / 3600).toFixed(1) + " hours, so the step pays. At 10,019 digits a batch of 4,096 takes " + (4096 / TR.worth["1040"].tests_per_second / 60).toFixed(0) + " minutes, and 7.7% of that is " + (0.0769 * 4096 / TR.worth["1040"].tests_per_second).toFixed(0) + " seconds, so it does not."),
          p("With the sieve to 10^{13} the expected time per prime at 101,108 digits falls from " + w.hours_per_prime_before.toFixed(1) + " to " + trWorth("10496", 1e13).hours_per_prime_one_batch.toFixed(1) + " hours. The depth beyond which further sieving costs more than it saves is about 10^{10} at 10,019 digits, 10^{12} at 30,209 digits and 10^{13} at 101,108 digits on this GPU (Figure " + fn("deepgain") + "); it moves up if several batches share one sieve, whose cost does not depend on the number of candidates."
            + (PSV ? " As an end-to-end check, a batch of " + fmt(PSV.tested) + " candidates of 10,019 digits from the list sieved to 10^{13} contained " + PSV.proven + " primes (9.5 expected), each confirmed with GMP and PARI as in Section 7.5: N = 2^{33280} − n·2^{16640} + 1 for n = " + PSV.primes.map((x) => x.n).join(", ") + ". The first four are those found before." : "")),
          ...figure("deepgain", "fig_deepgain.png", 500, "The last three columns of Table " + tn("trillion") + ": expected primes per hour relative to the sieve to 10^{9}, with the time of the deeper sieve charged to one batch."),
        ];
      })() : [p("Not yet run.")]),
  sub("7.8. A faster prime maker"),
  ...(WH && WH.count && WH.same_lists ? (() => {
    const rows = WH.count.rows, top = rows[rows.length - 1], sl = WH.same_lists.rows, okA = WH.count.all_equal && WH.same_lists.all_identical;
    const t23 = TR ? trStage(1e12) : null;
    const WF = DATA.wheel_figure || null;
    const pending = [];
    if (!WH["37B"]) pending.push("the fair timing of test 37B");
    if (!(WH.downstream && "37C" in WH.downstream)) pending.push("test 37C");
    return [
      plain("The deeper sieve of Section 7.7 spends nearly all its time making the primes it sieves with, not striking out candidates. This section rebuilds that prime maker in the best-known form of the Sieve of Eratosthenes. Multiples of 2, 3 and 5 are never stored, so one byte holds a block of 30 numbers, and the pattern of 7, 11 and 13 is copied in rather than struck. The list of primes that comes out is the same as before, so nothing that uses it changes.", "a faster prime maker"),
      p("In the sieve to 10^{12} of Section 7.7, making the primes took " + (t23 ? fmt(t23.seconds_sieve, 1) + " s and packing them " + fmt(t23.seconds_pack, 1) + " s" : "most of the time") + ", against a few seconds for striking the candidates. The new maker (`gpu_wheel.py`) stores only the numbers with no factor 2, 3 or 5, eight of every thirty, so that bit j of byte k stands for 30k + r_{j} with r_{j} running through 1, 7, 11, 13, 17, 19, 23 and 29. The primes 7, 11 and 13 are not struck at all: their combined pattern repeats every 7 · 11 · 13 = 1,001 bytes and is copied in, which does the work of a wheel on 2, 3, 5 and 7 and a little more. Primes from 17 up to a few thousand are struck by threads that each own a piece of the slice, so that no two threads touch the same word; larger primes are struck by one thread each, clearing bits with atomic operations because several threads may touch one word. The surviving bits are counted and written out in the form the sieve of Section 7.7 already takes."),
      p("Test 37A asked for exactly the same primes, and passed" + (okA ? "" : " only in part") + ". The numbers made in (10^{9}, 10^{10}], (10^{10}, 10^{11}] and (10^{11}, 10^{12}] are " + andList(rows.map((r) => fmt(r.primes))) + ", " + (WH.count.all_equal ? "equal to" : "NOT equal to") + " the known counts, and on three slices of 10^{8} numbers starting at 10^{9}, at 10^{11} and just below 10^{12} the lists of primes (" + andList(sl.map((r) => fmt(r.primes_new))) + ") are " + (WH.same_lists.all_identical ? "identical" : "NOT identical") + " to those of the present maker."
        + " Up to 10^{12} the new maker took " + fmt(top.seconds_sieve, 1) + " s to sieve and " + fmt(top.seconds_pack, 1) + " s to pack" + (WF && !WF.fair ? ", against " + fmt(WF.rows[0].seconds, 1) + " s for the present maker in the sieve to 10^{12} of Section 7.7 (" + fmt(t23.seconds_sieve + t23.seconds_pack, 1) + " s in the run to 10^{13})" : "") + ". That run shared the graphics card with another job, so it understates the gain."),
      ...(WH["37B"] && WH.time_old && WH.time_new ? [p("Test 37B timed both makers over (10^{9}, 10^{11}], each in a fresh process with nothing else on the graphics card: " + fmt(WH.time_old.seconds, 1) + " s for the present maker and " + fmt(WH.time_new.seconds, 1) + " s for the new one, " + WH["37B"].times_faster.toFixed(2) + " times faster. The pass mark was 1.5 and the prediction 2 to 3; the criterion " + (WH["37B"].pass ? "was met." : "failed."))] : []),
      ...(WH.downstream && "37C" in WH.downstream ? [p("Test 37C: with the new maker the roof formula's deeper sieve strikes " + fmt(WH.downstream.struck_with_new_maker) + " of " + fmt(WH.downstream.candidates) + " candidates of 10,019 digits from 10^{9} to 10^{11}, against " + fmt(WH.downstream.struck_with_present_maker) + " with the present one; the criterion " + (WH.downstream["37C"] ? "was met." : "failed."))] : []),
      ...(pending.length ? [p(pending.join(" and ").replace(/^t/, "T") + " had not been run when this draft was built. What the new maker buys is in any case modest: at 101,108 digits the sieve to 10^{13} is a small part of an eleven-hour batch, and at 10,019 digits a sieve to 10^{12} would pay for a single batch only with a maker about sixteen times faster.")] : []),
      ...(WF ? figure("wheel", "fig_wheel.png", 500, WF.fair ? "Time to make every prime from 10^{9} to 10^{11} with the present prime maker and the wheel maker, each in a fresh process with nothing else on the graphics card (test 37B)." : "Time to make every prime from 10^{9} to 10^{12} with the present prime maker (Section 7.7) and the wheel maker. The wheel maker's time was taken while the graphics card was shared with another job, so the comparison understates its speed.") : []),
    ];
  })() : [p("Not yet run.")]),
  sub("7.9. Transform squaring"),
      ...(PV && PB && NTT && TR ? (() => {
        const b = NTT.best, big = nttRate(10496), mid = nttRate(3136), old = TGAIN ? TGAIN.after.tests_per_second : 0.0747, h = nttHours(1e13);
        const small = nttRate(1040, 4096), oldSmall = DATA.proven_rate.rows.filter((r) => r.limbs === 1040).slice(-1)[0];
        const shape = { 1040: [12, 17], 3136: [13, 25], 10496: [15, 21] }, dg = { 1040: "10,019", 3136: "30,209", 10496: "101,108" };
        return [
          plain("School squaring multiplies every digit by every digit. The transform method avoids that. The digits of the number are treated as a list. A transform turns the list into another list of the same length, in which squaring the number becomes simply squaring each entry on its own. The inverse transform and a round of carrying then give the digits of the square. The work grows only a little faster than the length of the number. The earlier attempt (Section 7.3) used decimal fractions, which need rounding and safety checks. This one does all its arithmetic with whole-number remainders modulo one special prime, so the result is exact.", "transform squaring"),
          p("The floating-point FFT of Section 7.3 was slower than schoolbook squaring. A second attempt (`gpu_ntt.py`) uses instead a number-theoretic transform modulo the prime p = 2^{64} − 2^{32} + 1, for which 2^{64} ≡ 2^{32} − 1 and 2^{96} ≡ −1, so that a product of two residues is reduced with shifts, additions and subtractions alone. The number is cut into digits of w bits, with w and the length 2^{L} chosen so that twice the number of digits is at most 2^{L} and every coefficient of the square is below 2^{62}; the square is then recovered exactly, with no rounding. The forward transform is decimation in frequency and the inverse decimation in time, so no reordering is needed; the pointwise squaring and the factor 2^{−L} are merged into the last forward pass. Each GPU thread carries out the whole squaring for one candidate, and to limit memory traffic it performs five stages at a time on 32 values held in registers (four stages at a time was about 20% slower, three about 50%)."),
          worked("To square 123, with remainders modulo 17 and lists of length 8. The digits, lowest first, are (3, 2, 1, 0, 0, 0, 0, 0). The transform evaluates 3 + 2x + x² at the eight powers of 2 modulo 17 (2 is an eighth root of 1, since 2⁸ = 256 = 15·17 + 1), which gives (6, 11, 10, 15, 2, 3, 11, 0). Squaring each entry modulo 17 gives (2, 2, 15, 4, 4, 9, 2, 0). The inverse transform of that list is (9, 12, 10, 4, 1, 0, 0, 0), and these are the coefficients of (3 + 2x + x²)² = 9 + 12x + 10x² + 4x³ + x⁴. Carrying in base ten (12 leaves 2 and carries 1; 10 + 1 leaves 1 and carries 1; 4 + 1 = 5) gives the digits 9, 2, 1, 5, 1, lowest first, that is 15,129 = 123². The program does the same with the prime 2^{64} − 2^{32} + 1 in place of 17, digits of 17 to 25 bits in place of decimal digits, and lists of 4,096 to 32,768 entries."),
          p("On 2,001 inputs at each of three sizes, including the all-ones input, the squares agree with Python's exactly. Table " + tn("ntt") + " compares the time for one squaring of a whole batch with the whole step (squaring and reduction) of the Karatsuba program. Substituted for the Karatsuba squaring in `gpu_proven_big.py` and nothing else changed (`gpu_proven_ntt.py`), it gives the same verdicts on 2,000 candidates of 2,004 digits and the same ten primes among 4,096 candidates of 10,019 digits; the complete test then runs at " + big.tests_per_second.toFixed(4) + " tests per second at 101,108 digits against " + old.toFixed(4) + " (a factor of " + (big.tests_per_second / old).toFixed(2) + ") and at " + mid.tests_per_second.toFixed(2) + " against 1.74 at 30,209 digits, but at " + small.tests_per_second.toFixed(1) + " against " + oldSmall.tests_per_second.toFixed(1) + " at 10,019 digits, where Karatsuba is kept (Figure " + fn("transform") + "). The squaring now accounts for " + fmt(1e3 * b["10496"].seconds_per_squaring) + " of the " + fmt(1e3 * big.seconds_per_squaring_step) + " ms of a step at 101,108 digits; the reduction has not been tuned. Sixteen thousand candidates at once are no faster than eight thousand."),
          ...tbl("ntt", "Squaring by a number-theoretic transform modulo 2^{64} − 2^{32} + 1 against the present step (Karatsuba squaring and reduction), per batch.",
            ["Digits", "Transform length", "Digit size (bits)", "Candidates at once", "Transform squaring (ms)", "Present step (ms)", "Ratio"],
            [1040, 3136, 10496].map((nl) => [dg[nl], "2^{" + shape[nl][0] + "}", String(shape[nl][1]), fmt(b[nl].batch), (1e3 * b[nl].seconds_per_squaring).toFixed(1), (1e3 * b[nl].present_seconds_per_step).toFixed(1), (1 / b[nl].ratio).toFixed(2)]),
            [0.8, 0.9, 0.8, 0.9, 1.1, 0.9, 0.6]),
          ...figure("transform", "fig_transform.png", 500, "Complete tests per second of the proven-roof program with Karatsuba squaring and with transform squaring (logarithmic axes). The two cross between 10,019 and 30,209 digits."),
          p("With this squaring and the sieve to 10^{13}, the expected time per prime at 101,108 digits is about " + h.hours.toFixed(1) + " hours, the time of the sieve included (Figure " + fn("bigprime") + "); a batch of 8,192 takes " + big.hours_per_batch.toFixed(1) + " hours and contains a prime with probability about " + h.chanceBatch.toFixed(2) + ". No such run has been made."),
          (() => {
            const lnN = 32 * 10496 * Math.LN2, chance = 1.781 * Math.log(1e13) / lnN, exp = big.batch * chance, secs = big.batch / big.tests_per_second;
            return worked("The " + ((secs + trSecs(1e13)) / exp / 3600).toFixed(1) + " hours, step by step. A number of 101,108 digits has natural logarithm " + fmt(lnN) + ". After a sieve to 10^{13} the chance that a candidate is prime is 1.781 × ln 10^{13}/" + fmt(lnN) + " = 53.31/" + fmt(lnN) + ", about one in " + fmt(1 / chance) + " (Proposition 6.1). A batch of " + fmt(big.batch) + " is therefore expected to contain " + fmt(big.batch) + "/" + fmt(1 / chance) + " = " + exp.toFixed(2) + " primes, and it contains at least one with probability 1 − e^{−" + exp.toFixed(2) + "} = " + (1 - Math.exp(-exp)).toFixed(2) + ". At " + big.tests_per_second.toFixed(4) + " tests per second the batch takes " + fmt(big.batch) + "/" + big.tests_per_second.toFixed(4) + " = " + fmt(secs) + " seconds, and the sieve adds " + fmt(trSecs(1e13)) + ". One prime is therefore expected for every (" + fmt(secs) + " + " + fmt(trSecs(1e13)) + ")/" + exp.toFixed(2) + " = " + fmt((secs + trSecs(1e13)) / exp) + " seconds, which is " + ((secs + trSecs(1e13)) / exp / 3600).toFixed(1) + " hours.");
          })(),
          ...figure("bigprime", "fig_bigprime.png", 520, "Expected hours of running per proven prime of 101,108 digits after each change described in Sections 7.6, 7.7 and 7.9, the time of the sieve included."),
        ];
      })() : [p("Not yet run.")]),
  sub("7.10. The roof formula at 30,209 digits"),
  ...(RN ? (() => {
    const s = RN.selftest, c = RN.crosscheck, k17 = KFIND ? KFIND.c_values : [];
    const fresh = c.found.filter((x) => !k17.includes(x));
    const seen16 = fresh.filter((x) => big10k && big10k.prime_c_values && big10k.prime_c_values.includes(x));
    const proven = NTT ? nttRate(3136) : null;
    const t10 = RN_SIEVE ? RN_SIEVE["10019_digits"] : null;
    const okC = RN_SIEVE && RN_PREP ? RN_SIEVE["35C_so_far"] && RN_PREP.strikes_with_a_wrong_factor === 0 && Math.abs(RN_PREP.share_removed - RN_PREP.predicted_share) <= 0.02 : null;
    const pending = [];
    if (!RN_SIEVE) pending.push("the test of the new sieve stage (35C)");
    else if (!RN_PREP) pending.push("the part of test 35C at 30,209 digits");
    if (!RN30) pending.push("the search for a prime of 30,209 digits (35D)");
    const verdict = (ok) => (ok ? "Pass" : "Fail");
    return [
      plain("Until this point the transform squaring of Section 7.9 and the sieve beyond 10^{9} of Section 7.7 were built only for the proven shape of Section 7.5. The roof formula proper stopped at 10,019 digits, with Karatsuba squaring. Here it is given both. Its primes are of the kind that has no shortcut proof (Section 7.11), so the primes found here are probable primes.", "the roof formula at 30,209 digits"),
      p("The program `gpu_roof_ntt.py` uses the framework of Sections 7.5 to 7.9: all working numbers in ordinary GPU memory, the test run in slices with checkpoints, and the transform squaring of Section 7.9. Three things differ. The fold is that of Definition 7.2: since 2^{b} ≡ c (mod N) with c = n² + n + A < 2^{63}, the half of a square above 2^{b} is multiplied by c and added to the half below. The test is a Fermat test to base 3, 3^{N−1} ≡ 1 (mod N). Its exponent N − 1 = 2^{b} − c − 1 has every bit above bit 63 equal to 1 and the bitwise complement of c in its lowest 64 bits, so almost every squaring is followed by a multiplication by 3, which is one pass over the limbs and a fold. The sieve is that of Section 7.4 to 10^{9}, followed by a new stage from 10^{9} to 10^{12}. For each prime p it strikes the n at which p divides N(n), that is the roots of n² + n + (A − 2^{b}) modulo p; beyond 10^{9} the square root modulo a 64-bit prime is computed by Tonelli–Shanks in Montgomery form with 64-bit words."),
      p("Four tests were fixed in advance (Table " + tn("roofntt") + "). Test 35A asked that (i) at 309 digits the verdicts on " + fmt(s["309_digits"].candidates) + " unsieved values equal those of the program of Section 7.2, (ii) at 2,004 digits the verdicts on " + fmt(s["2004_digits"].candidates) + " candidates sieved to 10^{9} equal PARI's Fermat test to base 3, and (iii) at 10,019 digits the first 4,096 sieved candidates contain exactly the nine probable primes found with Karatsuba squaring in Section 7.4. Parts (i) and (ii) passed (" + s["309_digits"].differ + " and " + s["2004_digits"].differ + " verdicts differ). Part (iii) failed as written: the program found " + s["10019_digits"].found + " probable primes there, and only " + (c.found.length - fresh.length) + " of them are among the nine. The fault was in the test, not in the program: the run of Section 7.4 had not tested those 4,096 candidates, so the two programs tested different numbers. The failure stands in the record. The check that should have been written, 35A(iii′), was registered before it was run. It passed: on the same 4,096 candidates the verdicts equal those of the Karatsuba program of Section 7.4 (" + c.verdicts_differ_from_round_17_program + " differ), " + c.round_17_primes_passing + " of the nine earlier primes pass, and PARI's Fermat test to base 3 confirms " + c.found_confirmed_by_pari + " of the " + c.found.length + " probable primes found. " + fresh.length + " of these are not among the nine" + (seen16.length ? "; " + seen16.length + " of them had been found in Section 7.3, so " + (fresh.length - seen16.length) + " are new" : "") + ". All are listed in Appendix A."),
      ...(RN_RATE ? [p("Test 35B asked for at least 2.5 tests per second at 30,209 digits with 8,192 candidates at once, timed in a fresh run. The program runs " + RN_RATE.tests_per_second.toFixed(2) + " tests per second" + (proven ? ", against " + proven.tests_per_second.toFixed(2) + " for the proven shape with the same squaring (Section 7.9)" : "") + ". A batch takes " + fmt(RN_RATE.hours_per_batch * 60) + " minutes, and with a sieve to 10^{12} one probable prime is expected about every " + RN_RATE.expected_minutes_per_prime_sieved_to_1e12.toFixed(1) + " minutes. The criterion " + (RN_RATE.tests_per_second >= 2.5 ? "was met." : "failed."))] : []),
      ...(RN_SIEVE ? [p("Test 35C concerns the new sieve stage. For the primes of a short stretch just above 10^{9}, the candidates struck on the GPU " + (RN_SIEVE.stretch.identical ? "are exactly" : "are not") + " those computed in Python (" + fmt(RN_SIEVE.stretch.struck_by_gpu) + " and " + fmt(RN_SIEVE.stretch.struck_by_python) + "). At 10,019 digits " + t10.strikes_with_a_wrong_factor + " of " + fmt(t10.struck) + " strikes have a wrong factor, the share of candidates removed is " + (100 * t10.share_removed).toFixed(2) + "% against " + (100 * t10.predicted_share).toFixed(2) + "% predicted, and " + t10.known_primes_lost.length + " of the known probable primes " + (t10.known_primes_lost.length === 1 ? "was" : "were") + " struck."
        + (RN_PREP ? " At 30,209 digits " + RN_PREP.strikes_with_a_wrong_factor + " of " + fmt(RN_PREP.struck) + " strikes have a wrong factor and the share removed is " + (100 * RN_PREP.share_removed).toFixed(2) + "% against " + (100 * RN_PREP.predicted_share).toFixed(2) + "%. The criterion " + (okC ? "was met." : "failed.") : ""))] : []),
      ...(RN30 ? [p("Test 35D: one batch of " + fmt(RN30.tested) + " candidates of " + fmt(RN30.digits) + " digits, sieved to " + sieveTo(RN30.sieved_to) + ", took " + fmt(RN30.seconds / 60) + " minutes (" + RN30.tests_per_second.toFixed(2) + " tests per second). " + (RN30.found_by_gpu ? "The GPU reported " + RN30.found_by_gpu + " probable prime" + (RN30.found_by_gpu > 1 ? "s" : "") + ", of which " + RN30.confirmed + " passed both GMP's Fermat test to base 3 and PARI's BPSW test on the CPU" : "The GPU reported none") + ". The criterion " + (RN30["35D"] ? "was met." : "failed.")
        + (RN30_OK.length ? " These are probable primes, three times the length of the largest of this kind found before; no proof was attempted (Section 7.11). They are listed in Appendix A." : ""))] : []),
      ...(pending.length ? [p(pending.join(" and ").replace(/^t/, "T") + " had not finished when this draft was built.")] : []),
      ...tbl("roofntt", "Tests of the roof formula with transform squaring and the sieve to 10^{12} (`gpu_roof_ntt.py`).", ["Test", "Candidates", "Criterion", "Outcome", "Verdict"], [
        ["35A(i)", "309 digits, " + fmt(s["309_digits"].candidates) + " unsieved", "Verdicts equal those of Section 7.2", s["309_digits"].differ + " differ", verdict(s["309_digits"].differ === 0)],
        ["35A(ii)", "2,004 digits, " + fmt(s["2004_digits"].candidates) + " sieved to 10^{9}", "Verdicts equal PARI's, base 3", s["2004_digits"].differ + " differ", verdict(s["2004_digits"].differ === 0)],
        ["35A(iii)", "10,019 digits, first 4,096 sieved", "Exactly the nine primes of Section 7.4", s["10019_digits"].found + " found, " + (c.found.length - fresh.length) + " of the nine", "Fail as written"],
        ["35A(iii′)", "The same 4,096", "Verdicts as the Karatsuba program; the nine pass; PARI confirms the finds", c.verdicts_differ_from_round_17_program + " differ; " + c.round_17_primes_passing + " of 9; " + c.found_confirmed_by_pari + " of " + c.found.length, verdict(c["35A_iii_prime"])],
        ["35B", "30,209 digits, 8,192 at once", "At least 2.5 tests per second", RN_RATE ? RN_RATE.tests_per_second.toFixed(2) : "not run", RN_RATE ? verdict(RN_RATE.tests_per_second >= 2.5) : "–"],
        ["35C", "Primes above 10^{9}; 10,019 and 30,209 digits", "Strikes as Python; every factor true; share within 2 points of 25%; no known prime struck",
          RN_SIEVE && RN_PREP ? (RN_SIEVE.stretch.identical ? "identical" : "not identical") + "; " + (t10.strikes_with_a_wrong_factor + RN_PREP.strikes_with_a_wrong_factor) + " wrong; " + (100 * t10.share_removed).toFixed(1) + "% and " + (100 * RN_PREP.share_removed).toFixed(1) + "%; " + t10.known_primes_lost.length + " struck"
            : RN_SIEVE ? (RN_SIEVE.stretch.identical ? "identical" : "not identical") + "; 10,019 digits: " + t10.strikes_with_a_wrong_factor + " wrong, " + (100 * t10.share_removed).toFixed(1) + "%, " + t10.known_primes_lost.length + " struck; 30,209 digits not finished" : "not finished", okC === null ? "–" : verdict(okC)],
        ["35D", "30,209 digits, one batch sieved to 10^{12}", "At least one probable prime confirmed by GMP and BPSW", RN30 ? RN30.confirmed + " confirmed of " + RN30.found_by_gpu + " found" : "not finished", RN30 ? verdict(RN30["35D"]) : "–"],
      ], [0.7, 1.3, 1.7, 1.4, 0.6]),
      ...(ROOF30_FIG ? figure("roof30k", "fig_roof30k.png", 480, "The largest probable primes of the roof formula, by stage of the project.") : []),
    ];
  })() : [p("Not yet run.")]),
  sub("7.11. General proofs for roof primes"),
  ...(ECPP ? (() => {
    const f = ECPP.fit, pr = ECPP.proved, top = pr[pr.length - 1];
    const form = (r) => "2^{" + r.bits + "} − " + r.c;
    const secs = (s) => (s < 100 ? s.toFixed(1) : fmt(s));
    const nFit = ECPP.rows.filter((r) => r.certificate_valid && r.seconds_proof > 1).length;
    const word = (n) => ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"][n] || fmt(n);
    const tA = ECPP.rows.every((r) => r.certificate_valid), tB = Math.max(f.days_from_fit, f.days_from_last_two) <= 7;
    return [
      plain("The primes of Sections 7.5 to 7.9 are proven because of their shape: N − 1 is divisible by a large power of two, and Proposition 7.3 turns one exponentiation into a proof. The primes of the roof formula itself, 2^{b} − c with c a 17-digit number, have no such shape. Nothing useful is known about the factors of N − 1 or N + 1, so a proof needs a general method. The one used here is ECPP, elliptic curve primality proving. It reduces the primality of N to that of a smaller number, again and again, and records every step in a certificate, which can be checked much faster than it was made. It is far slower than finding the prime.", "general proofs"),
      p("We used PARI/GP's `primecert` " + cite("pari") + ", which implements ECPP, on one processor thread, and checked every certificate with `primecertisvalid`. One roof prime was proved at each of " + word(ECPP.rows.length) + " sizes (Table " + tn("ecpp") + "): at 1,002 digits one of the fifty primes of Section 7.2, and at the other sizes the first prime 2^{b} − (n² + n + A) found on the CPU with the constant A of that run. The certificates of the two largest proofs are kept in `results/ecpp_cert_3328.json` and `results/ecpp_cert_6656.json`, and `python checks/ecpp_time.py check BITS` checks one again. The criterion fixed in advance (test 34A) was that every certificate be accepted; " + (tA ? "it was met. Thus " + form(top) + " is a proven prime of " + fmt(top.digits) + " digits." : "it failed.")),
      ...tbl("ecpp", "General proofs (ECPP, PARI/GP `primecert`, one thread) of roof primes. A step of the certificate reduces the primality of one number to that of a smaller one.", ["Digits", "Number", "Seconds to prove", "Steps in the certificate", "Certificate valid"],
        ECPP.rows.map((r) => [fmt(r.digits), form(r), secs(r.seconds_proof), String(r.steps), r.certificate_valid ? "yes" : "no"]), [0.6, 2.2, 0.9, 0.9, 0.8]),
      p("The criterion of test 34B was that a fit time = constant × digits^{k} to the measured times, extrapolated to 10,019 digits, give at most 7 days on one thread. Fitted to the " + word(nFit) + " times by least squares on logarithms, k = " + f.exponent_all_points.toFixed(2) + ", so that each doubling of the length multiplies the time by about " + Math.pow(2, f.exponent_all_points).toFixed(0) + "; between the two largest sizes k = " + f.exponent_last_two.toFixed(2) + ". At 10,019 digits this gives " + f.days_from_fit.toFixed(1) + " days by the fit and " + f.days_from_last_two.toFixed(1) + " days by the exponent of the two largest sizes (Figure " + fn("ecpp") + "). The criterion " + (tB ? "was met." : "failed, as had been predicted. A proof of a 10,019-digit roof prime was therefore not attempted, and the " + (N10K || "") + " roof primes of 10,019 digits in Appendix A remain probable primes.")),
      ...figure("ecpp", "fig_ecpp.png", 500, "Time for PARI's ECPP to prove a roof prime on one thread, against its number of digits (logarithmic axes). The dashed line continues the fit to 10,019 digits; the point there is extrapolated, not measured."),
      p("For scale only: Enge " + cite("enge") + " reports wall-clock times for the first prime after 10^{n} on a machine with 128 cores. For PARI they are 0.30, 3.6, 41, 92 and 820 minutes at 1,000, 2,000, 4,000, 5,000 and 10,000 digits; for the CM program, 5.2, 15, 47, 51 and 220 minutes with all cores, and 0.80, 15, 210 and 510 minutes on one core up to 5,000 digits. Those numbers, machine and thread counts differ from ours, so the figures are not a direct comparison. We have not run the CM program."),
    ];
  })() : [p("Not yet run.")]),
  sub("7.12. A CPU baseline, and repeatability"),
  plain("The speed figures so far compare the graphics card with slow reference programs. This section compares it with GMP, a widely used and carefully optimised library for arithmetic on large numbers, running on every thread of the processor and given exactly the same candidates."),
  ...(RACE ? [
    p("To replace the estimate of Remark 7.1 by a measurement, the same base-3 Fermat test was run with GMP (through the gmpy2 package) on 12 processes, the full capacity of the processor. GMP was given the candidates produced by the GPU's deep sieve, so only the testing is compared, which slightly favours the CPU. GMP makes no use of the special form of the modulus. The GPU side is the program of Sections 7.2 to 7.4. One processor thread was occupied by another job during the measurement."),
    ...tbl("race", "The GPU against GMP on 12 processes (tests per second on the same candidates).", ["Digits", "GPU", "GMP, 12 processes", "Ratio", "Verdicts compared", "Verdicts that differ"],
      RACE.rows.map((r) => [fmt(r.digits), fmt(r.gpu_tests_per_second, r.gpu_tests_per_second < 1000 ? 1 : 0), fmt(r.cpu_tests_per_second, r.cpu_tests_per_second < 1000 ? 1 : 0), r.ratio.toFixed(1),
        `${fmt(r.cpu_tested)} (${fmt(r.primes_among_checked)} prime)`, String(r.verdict_mismatches)]), [0.7, 1.2, 1.2, 0.6, 1.5, 1]),
    p("The estimate made in Remark 7.1 (45 to 80) was too low at small sizes. The advantage shrinks as the numbers grow, because GMP moves to sub-quadratic multiplication for long operands. All verdicts agree."),
  ] : []),
  ...(REPEAT ? [
    p("Each rate in this report was measured in a single run. Table " + tn("repeat") + " shows five consecutive runs of four of them."),
    ...tbl("repeat", "Five repeated runs.", ["Quantity", "Digits", "Mean", "Lowest", "Highest", "Spread"],
      REPEAT.rows.map((r) => [r.what.replace(", probable primes per second", " (primes per second)").replace(", tests per second (2,048 candidates)", " (tests per second)"), fmt(r.digits), fmt(r.mean, r.mean < 1000 ? 1 : 0), fmt(r.low, r.low < 1000 ? 1 : 0), fmt(r.high, r.high < 1000 ? 1 : 0), r.spread_percent.toFixed(1) + "%"]), [2.2, 0.6, 0.9, 0.9, 0.9, 0.6]),
  ] : []),


  sec("8. A new shape: the spiral formula"),
  ...(SP ? (() => {
    const A = SP["36A"], B = SP["36B"], C = SP["36C"], D = SP["36D"], D2 = SP["36D2"], D3 = SP["36D3"], D4 = SP["36D4"], E = SP["36E"];
    const Ls = ["4", "8", "16"].filter((L) => A[L]);
    const verdict = (ok) => (ok ? "Pass" : "Fail");
    // the worked example: z = 3 + 11i, L = 4 (all values below 2^53, so exact in JavaScript)
    const wa = 3, wb = 11, x2 = wa * wa - wb * wb, y2 = 2 * wa * wb, u = x2 * x2 - y2 * y2, v = 2 * x2 * y2;
    const wN = u * u + (v - 1) * (v - 1), wn = wa * wa + wb * wb, gcd = (p, q) => (q ? gcd(q, p % q) : Math.abs(p)), wg = gcd(u, v), we = (u * u + v * v) / wg;
    const sgn = (t) => (t < 0 ? " − " + fmt(-t) : " + " + fmt(t));
    return [
      plain("A formula for producing primes has four wishes. It should be plentiful (thousands of candidates at any size), rich (few small primes can divide its values), cheap (its multiplication fits the transform with nothing wasted) and certain (a prime it finds can be proven quickly). The formulas of Section 7 meet at most two of these at once. The spiral formula takes a point of the square grid, z = a + bi, as a complex number, raises it to a power L that is a power of two (its powers wind outwards in a spiral), subtracts i, and takes the squared size. Every grid point gives a candidate. Sections 8.1 to 8.5 test the idea on small numbers on the processor; Sections 8.6 to 8.8 report the first runs on the graphics card, at about 24,000 and 46,000 digits.", "the spiral formula"),
      sub("8.1. Definition and the factor law"),
      thm("Definition 8.1", "Let L ≥ 4 be a power of two and z = a + bi a Gaussian integer with a ≡ b (mod 2). The spiral formula is"),
      eq("spiral", [mr("N(z) = |"), msup("z", "L"), mr(" − i|² = "), msup("(a² + b²)", "L"), mr(" − 2 Im("), msup("z", "L"), mr(") + 1.")]),
      rem("Remark 8.2", "For b = 0, N(z) = a^{2L} + 1, so the family contains the one-variable shape (generalised Fermat numbers) as its axis. Since i^{L} = 1, z and iz give the same N(z), and z and its conjugate z̄ give N(z) and the companion |z^{L} + i|². Since a ≡ b (mod 2), a² + b² is even and N(z) is odd."),
      ...(DATA.spiral_how ? figure("spiral_how", "fig_spiral_how.png", 480, "How one spiral number is made, for z = 3 + 11i and L = 4: the powers z, z² and z⁴ drawn with a logarithmic radius, and the last two steps written out.") : []),
      thm("Proposition 8.3 (factor law)", "Let p be an odd prime dividing N(z). Then either p ≡ 1 (mod 4L), or p ≡ −1 (mod 2L) and p² divides N(z)."),
      proof("N(z) = (z^{L} − i)(z̄^{L} + i), and complex conjugation exchanges the two factors, so some prime 𝔭 of Z[i] above p divides z^{L} − i. Then z is prime to 𝔭 and z^{L} ≡ i (mod 𝔭), so z^{4L} ≡ 1 and z^{2L} ≡ −1 ≢ 1, because p is odd. As 4L is a power of two, z has order exactly 4L in (Z[i]/𝔭)^{×}, whose order is p − 1 if p splits and p² − 1 if p is inert. In the first case p ≡ 1 (mod 4L). In the second p ≡ 3 (mod 4), so p − 1 ≡ 2 (mod 4) and 2L divides p + 1; moreover 𝔭 = (p), so p divides z^{L} − i itself, and, being its own conjugate, also z̄^{L} + i; hence p² | N(z)"),
      sub("8.2. Point counts and a proof of primality"),
      thm("Proposition 8.4 (point count)", "Suppose N = N(z) is prime and put π = z^{L} − i, so that N = ππ̄. The four curves y² = x³ − kx modulo N, with k running over the four classes of (Z/N)^{×} modulo fourth powers, have N + 1 ± 2 Re π and N + 1 ± 2 Im π points. In particular one of them has N + 1 + 2 Im π = (a² + b²)^{L} points."),
      proof("(Sketch.) These curves have complex multiplication by Z[i]. For a prime N ≡ 1 (mod 4) the Frobenius endomorphism of the reduction is an element of Z[i] of norm N, so it is επ or επ̄ with ε a unit, and changing k through the four classes runs through the four units; the set of counts is the same for π and π̄. The number of points is N + 1 − 2 Re(επ), which for ε = ±1, ±i gives the four values stated. Finally Im π = Im(z^{L}) − 1, so N + 1 + 2 Im π = (a² + b²)^{L} − 2 Im(z^{L}) + 1 + 1 + 2 Im(z^{L}) − 2 = (a² + b²)^{L}. The general setting is that of " + cite("asw")),
      thm("Proposition 8.5 (a proof of primality)", "Let N = N(z), write z^{L} = u + vi and e = (u² + v²)/gcd(u, v), and suppose e > (N^{1/4} + 1)². If for some k with gcd(2k, N) = 1 there is a point P on y² = x³ − kx modulo N with eP = O and with (e/q)P strongly non-zero (its third projective coordinate a unit modulo N) for every prime q dividing e, then N is prime."),
      proof("This is the argument of Goldwasser and Kilian. Suppose N is composite and let r be a prime factor with r ≤ √N. As gcd(2k, N) = 1 the curve is non-singular modulo r. The image of P modulo r satisfies eP = O and (e/q)P ≠ O for every prime q | e, so its order is exactly e. By Hasse's bound e ≤ #E(F_{r}) ≤ (√r + 1)² ≤ (N^{1/4} + 1)², a contradiction"),
      rem("Remark 8.6 (a mistake, and its correction)", "The first version of this step, registered as test 36D, asked for a point of order exactly (a² + b²)^{L}, the number of points of Proposition 8.4. No such point exists. As for any curve with complex multiplication by Z[i], the group of points is, as a Z[i]-module, isomorphic to Z[i] modulo the Frobenius minus one, here an associate of z^{L}; since a ≡ b (mod 2), 1 + i divides z, so the rational integer 2^{L/2} divides z^{L}, the group is not cyclic in its 2-part, and the largest order of a point is the e of Proposition 8.5. Test 36D therefore proved " + D.proven + " of " + D.primes + " primes. With the corrected step (36D′) " + D2.proven + " of " + D2.primes + " were proven within 40 curves, " + D2.average_curves.toFixed(1) + " on average; the one exception was first put down to bad luck, wrongly, and allowing 400 curves (36D″) changed nothing (" + D3.proven + " of " + D3.primes + "). The exception lies on the axis. On the axis b = 0 and on the diagonal a = b, z^{L} is a rational integer, e is only about √N, and the curve proof cannot work. Those numbers do not need it: there N − 1 = (a² + b²)^{L} is completely factored once a² + b² is, and the classical proof from the factorisation of N − 1 applies. The complete procedure (36D‴) uses it on the axis and the diagonal and Proposition 8.5 elsewhere."),
      worked("Take z = " + wa + " + " + wb + "i and L = 4. Then z² = " + (x2 < 0 ? "−" + fmt(-x2) : fmt(x2)) + sgn(y2) + "i and z⁴ = " + fmt(u) + sgn(v) + "i, so N = " + fmt(u) + "² + " + fmt(Math.abs(v - 1)) + "² = " + fmt(wN) + ", which is prime, and N ≡ " + (wN % 16) + " (mod 16) as Proposition 8.3 requires. Here a² + b² = " + wn + " and " + wn + "⁴ = " + fmt(wn ** 4) + " = " + fmt(u) + "² + " + fmt(Math.abs(v)) + "², and indeed N = " + fmt(wn ** 4) + " + 2 × " + fmt(Math.abs(v)) + " + 1. Since gcd(" + fmt(u) + ", " + fmt(Math.abs(v)) + ") = " + wg + ", the largest order of a point is e = " + fmt(wn ** 4) + "/" + wg + " = " + fmt(we) + ", far above (N^{1/4} + 1)² ≈ " + fmt((Math.pow(wN, 0.25) + 1) ** 2) + ". One point of order e on the right curve therefore proves N prime."),
      sub("8.3. Arithmetic in the complex base"),
      p("An element of Z[i]/(z^{L} − i), which is Z/N when N is prime, is written as a string of L digits in base z, the sum of d_{j}z^{j} over j < L, each digit being the Gaussian integer of least norm in its class modulo z, so that |d|² ≤ |z|²/2. Since z^{L} ≡ i, the product of two strings is a wrap-around convolution with X^{L} = i: a term that passes the top re-enters at the bottom multiplied by i. Carries are made by rounded division by z, and a carry out of the top digit re-enters at the bottom multiplied by i. There is no zero half and no separate reduction. For the transform, one 64-bit word holds one complex digit x + yi as x + 2^{48}y modulo p = 2^{64} − 2^{32} + 1, since (2^{48})² = 2^{96} ≡ −1 (mod p). A word is decoded back to (x, y) by reduction modulo the lattice of pairs with x + 2^{48}y ≡ 0 (mod p), which is spanned by (2^{32} − 1, −2^{16}) and (2^{16}, 2^{32} − 1). Each coefficient of a product is a sum of L terms of size at most |z|²/2, so decoding is exact while L(a² + b²)/2 < 2^{31}."),
      sub("8.4. Tests on small numbers"),
      p("Five tests were fixed in advance (Table " + tn("spiral") + "). For the factor law, " + fmt(Ls.reduce((t, L) => t + A[L].candidates, 0)) + " values of z at L = 4, 8 and 16 were searched for prime factors below 100,000, and none broke Proposition 8.3. For L = 8 and a² + b² ≤ " + fmt(B.radius) + "², numbers of up to " + B.largest_spiral_prime_digits + " digits, the spiral gives " + fmt(B.spiral_primes) + " probable primes among " + fmt(B.spiral_candidates) + " candidates, against " + B.one_variable_primes_same_range + " for a^{16} + 1 in the same range, " + fmt(B.times_as_many_primes) + " times as many, with richness " + B.spiral_richness.toFixed(2) + " against " + B.one_variable_richness.toFixed(2) + " (Figure " + fn("spiral") + "); the older two-base family a^{16} + b^{16} " + cite("bjorn") + " gives about half as many as the spiral at the same richness (Section 8.9). The point count of Proposition 8.4 held for every prime tried, and the complete proof procedure proved all " + D4.proven + " probable primes of " + D4.digits[0] + " to " + D4.digits[1] + " digits tried, the hardest after " + D4.most_curves + " curves, and none of " + D4.composites + " composites. The arithmetic of Section 8.3 gave exact products, and at L = " + fmt(E.b.L) + " it carries a² + b² up to 2^{" + E.b.best.log2_norm.toFixed(2) + "}, that is " + E.b.best.log2_norm.toFixed(1) + " bits per transform word against " + E.b.bits_per_word_now + " in the roof program, " + E.b.ratio.toFixed(2) + " times as much."),
      ...tbl("spiral", "Tests of the spiral formula on small numbers (`spiral_lab.py`).", ["Test", "Question", "Outcome", "Verdict"], [
        ["36A", "Every prime factor below 100,000 obeys Proposition 8.3 (L = 4, 8, 16)", fmt(Ls.reduce((t, L) => t + A[L].factors_1_mod_4L + A[L].factors_minus1_mod_2L_squared, 0)) + " factors; " + Ls.reduce((t, L) => t + A[L].exceptions, 0) + " exceptions", verdict(A["36A"])],
        ["36B", "At least 100 times the primes of a^{16} + 1, and at least 0.8 of its richness", fmt(B.spiral_primes) + " against " + B.one_variable_primes_same_range + "; richness ratio " + B.richness_ratio.toFixed(2), verdict(B["36B"])],
        ["36C", "(a² + b²)^{L} is one of the four point counts", ["4", "8"].reduce((t, L) => t + C[L].norm_power_is_a_point_count, 0) + " of " + ["4", "8"].reduce((t, L) => t + C[L].primes_tried, 0) + " primes", verdict(C["36C"])],
        ["36D", "First proof step: all primes proven within 40 curves, no composite", D.proven + " of " + D.primes + " proven; " + D.composites_proven + " composites", verdict(D["36D"])],
        ["36D′", "Corrected step (Proposition 8.5), within 40 curves", D2.proven + " of " + D2.primes + "; " + D2.composites_proven + " composites", verdict(D2["36D2"])],
        ["36D″", "The same with up to 400 curves", D3.proven + " of " + D3.primes + "; the miss is on the axis", verdict(D3["36D3"])],
        ["36D‴", "Proposition 8.5 off the axis and diagonal, the N − 1 proof on them", D4.proven + " of " + D4.primes + " (at most " + D4.most_curves + " curves); " + D4.composites_proven + " of " + D4.composites + " composites", verdict(D4["36D4"])],
        ["36E", "Complex-base products exact; capacity at least 2^{16.3}; one-word transform exact", fmt(E.a.products - E.a.products_wrong) + " of " + fmt(E.a.products) + "; 2^{" + E.b.best.log2_norm.toFixed(2) + "}; " + (E.c.pairs - E.c.pairs_with_a_wrong_coefficient) + " of " + E.c.pairs, verdict(E["36E"])],
      ], [0.5, 2.4, 1.9, 0.5]),
      ...(SPM ? figure("spiral", "fig_spiral.png", 420, "Grid points z = a + bi, 1 ≤ a ≤ " + SPM.radius + ", 0 ≤ b ≤ " + SPM.radius + ", a ≡ b (mod 2), for which N(z) = |z^{" + SPM.L + "} − i|² is a probable prime.") : []),
      p("__What these small tests did not show.__ Nothing up to this point had been run on the GPU (Sections 8.6 to 8.8 report the first runs), so the speed was a prediction: about " + E.b.ratio.toFixed(1) + " times the roof program's tests per second at equal size, from the capacity alone, before counting a cheaper sieve. The largest primes proven by these tests have " + D4.digits[1] + " digits. A proof by Proposition 8.5 costs several curve multiplications, each roughly ten times a primality test, paid only for numbers that have already passed the test. No sieve for a two-dimensional family had been written."),
      sub("8.5. The neighbour rule and the sibling grids"),
      ...(NBOK ? (() => {
        const G = NB_GRIDS.filter((g) => NB["38A"][g[0]]), A8 = NB["38A"], B8 = NB["38B"], C8 = NB["38C"], D8 = NB["38D"];
        const sum = (o, f) => G.reduce((t, g) => t + (o[g[0]] ? f(o[g[0]]) : 0), 0);
        const good = G.filter((g) => C8[g[0]] && C8[g[0]].primes);
        const bad = G.filter((g) => C8[g[0]] && !C8[g[0]].primes);
        const ok38Cp = good.every((g) => C8[g[0]].proven === C8[g[0]].primes && C8[g[0]].composites_proven === 0);
        const primes40 = sum(D8, (r) => r.primes), sq = D8[G[0][0]];
        const dig = [Math.min(...good.map((g) => C8[g[0]].digits[0])), Math.max(...good.map((g) => C8[g[0]].digits[1]))];
        const curves = good.map((g) => C8[g[0]].average_curves);
        return [
          plain("On the number line a number N has two neighbours, N − 1 and N + 1, and the classical proofs of primality work when one of them is completely factored. A number that is the size (norm) of a point π of a special grid has more neighbours: the grid points next to π, four on the square grid and six on the triangular one. The rule tested here is that the possible numbers of points on that grid's special curve, counted modulo N, are exactly the sizes of those neighbours. The spiral formula is the case in which one neighbour, z^{L}, is a perfect power, so that it is completely factored as soon as a² + b² is. The same arrangement works on seven other grids, six of which belong to Euler's lucky numbers.", "the neighbour rule"),
          thm("Proposition 8.7 (the neighbour rule)", "Let K be an imaginary quadratic field of class number one, O_{K} its ring of integers and U its group of units, and let E be an elliptic curve over Q with complex multiplication by O_{K}. Let N = Norm(π) be a prime, π ∈ O_{K}, with N prime to 6 and to the discriminant of E. Then the numbers of points over F_{N} of E and of its twists are the numbers N + 1 − Tr(uπ) = Norm(uπ − 1) = Norm(π − u^{−1}) for u ∈ U, that is, the norms of the neighbours π − u of π."),
          proof("(The standard reason.) For a split prime N = ππ̄ of good reduction, the Frobenius endomorphism of the reduction of E is an element of O_{K} of norm N, hence of the form uπ or uπ̄ with u ∈ U; twisting E runs u through all units, and π̄ gives the conjugate values, which have the same norms. The number of points is N + 1 − Tr(uπ) = Norm(uπ − 1) = Norm(u)·Norm(π − u^{−1}) = Norm(π − u^{−1}). For K = Q(i) and π = z^{L} − i this is Proposition 8.4. The rule is the principle on which the general method ECPP runs, and it is surely known to specialists; it is stated here because it explains the spiral formula and its siblings"),
          ...(DATA.neighbours ? figure("neighbours", "fig_neighbours.png", 500, "Neighbours on the number line, on the square grid and on the triangular grid, with the real example of Section 8.2.") : []),
          p("There are nine imaginary quadratic fields of class number one, and in each of them a curve with complex multiplication by the ring of integers can be taken with rational coefficients. Their rings of integers are grids with the norm forms x² + y² (the square grid), x² + xy + y² (the triangular grid), x² + 2y², and x² + xy + m·y² with m = 2, 3, 5, 11, 17 and 41, where m = (1 − D)/4 for the discriminants D = −7, −11, −19, −43, −67 and −163. These six values of m are Euler's lucky numbers, the constants m for which n² + n + m is prime for n = 0, …, m − 2. Each grid carries a sibling of the spiral formula: N(z) = Norm(z^{L} − i) on the square grid, N(z) = Norm(z^{L} + ω) on the triangular grid with ω a cube root of unity, and N(z) = Norm(z^{L} + 1) with z = x + yτ, τ² = τ − m and Norm(x + yτ) = x² + xy + m·y² on the six grids of Euler's numbers. By Proposition 8.7 a prime N(z) of any of these is provable once the norm of z, and hence of the neighbour z^{L}, is factored."),
          rem("Remark 8.8 (a grid that cannot work)", "On the grid x² + 2y², that is Z[√−2], the polynomial x⁴ + 1 factors as (x² + √−2·x − 1)(x² − √−2·x − 1). So for L ≥ 4 the number z^{L} + 1 always factors there, and N(z) is never prime: " + (D8["x^2 + 2y^2"] ? fmt(D8["x^2 + 2y^2"].candidates_odd) + " odd candidates below 10^{40}, no prime" : "no prime was found") + ". The square grid has the same factorisation of x⁴ + 1, which is why its formula uses z^{L} − i. There are therefore eight sibling formulas, not nine as first stated when test 38C was registered."),
          p("Four tests were fixed in advance (Table " + tn("neighbour") + "). Test 38A checked Proposition 8.7 numerically on each of the nine grids: for " + fmt(sum(A8, (r) => r.primes)) + " primes N = Norm(π) of 12 to 20 digits, the set of point counts of the grid's curve and its twists equals the set of norms of the neighbours of π in " + fmt(sum(A8, (r) => r.counts_equal_neighbour_norms)) + " cases. Test 38B found no exception to the factor law of Proposition 8.3, in its general form p ≡ 1 (mod wL) or p² dividing N(z) with wL dividing p² − 1, w the number of units, among " + fmt(sum(B8, (r) => r.factors_1_mod_wL + r.factors_dividing_twice)) + " prime factors on the nine grids. Test 38C failed as written: it asked for proofs on all nine grids, and the grid of Remark 8.8 has no primes. Its replacement 38C′, registered before it was run, asked for the eight other grids and passed: all " + fmt(sum(C8, (r) => r.primes || 0)) + " probable primes of " + dig[0] + " to " + dig[1] + " digits were proven and none of " + fmt(sum(C8, (r) => r.composites || 0)) + " composites was. A proof needed on average " + Math.min(...curves).toFixed(1) + " to " + Math.max(...curves).toFixed(1) + " random curves (Figure " + fn("proof_curves") + "), fewest on the grids with two units, where every second curve is the right one."),
          ...tbl("neighbour", "Tests of the neighbour rule and of the sibling formulas (`neighbour_lab.py`).", ["Test", "Question", "Outcome", "Verdict"], [
            ["38A", "Point counts equal the norms of the neighbours (nine grids)", fmt(sum(A8, (r) => r.counts_equal_neighbour_norms)) + " of " + fmt(sum(A8, (r) => r.primes)), A8["38A"] ? "Pass" : "Fail"],
            ["38B", "Factor law on every grid", fmt(sum(B8, (r) => r.factors_1_mod_wL + r.factors_dividing_twice)) + " factors; " + sum(B8, (r) => r.exceptions) + " exceptions", B8["38B"] ? "Pass" : "Fail"],
            ["38C", "All primes proven, no composite, on all nine grids", bad.length ? bad.map((g) => g[1]).join(", ") + ": no primes" : "all grids", bad.length ? "Fail as written" : "Pass"],
            ["38C′", "The same on the eight other grids", fmt(sum(C8, (r) => r.proven || 0)) + " of " + fmt(sum(C8, (r) => r.primes || 0)) + " proven; " + sum(C8, (r) => r.composites_proven || 0) + " of " + fmt(sum(C8, (r) => r.composites || 0)) + " composites", ok38Cp && C8["38C"] ? "Pass" : "Fail"],
            ["38D", "Primes below 10^{40} at L = 8 (a measurement)", fmt(primes40) + " on all grids together, " + fmt(sq.primes) + " on the square grid", "–"],
          ], [0.5, 2.3, 2.0, 0.6]),
          ...figure("grids", "fig_grids.png", 500, "Primes N(z) below 10^{40} at L = 8 on each of the nine grids (test 38D), with their richness. The grid x² + 2y² has none (Remark 8.8)."),
          ...figure("proof_curves", "fig_proof_curves.png", 500, "Random curves needed per proof on the eight working grids (test 38C′): the bar is the average, the tick the largest number for any one prime."),
          p("Measured below 10^{40} at L = 8 (test 38D, no pass mark), the eight working grids together give " + fmt(primes40) + " primes, against " + fmt(sq.primes) + " on the square grid alone. The triangular grid gives the most (" + fmt(D8[G[1][0]].primes) + ") and x² + xy + 2y² is the richest (" + D8["x^2 + xy + 2y^2"].richness.toFixed(2) + "). Not shown: anything at large size, and any arithmetic for the grids other than the square one."),
        ];
      })() : [p("Not yet run.")]),
      sub("8.6. The spiral formula on the graphics card"),
      ...(SG && SG.selftest && SG.sieve_4096 && S4 ? (() => {
        const t = SG.selftest, v = SG.sieve_4096, pr = SG.prooftest;
        const dmin = Math.min(...S4P.map((x) => x.digits)), dmax = Math.max(...S4P.map((x) => x.digits));
        const mins = S4P.map((x) => x.proof_seconds / 60), tries = S4P.map((x) => x.curves_tried);
        const ratio = SGRATE && ROOF24 ? SGRATE.tests_per_second / ROOF24.tests_per_second : null;
        return [
          plain("Everything above was done on small numbers on the processor. Round 30 put the spiral formula on the graphics card, at about 24,000 digits. The card never writes the number N(z) out: it works only with strings of complex digits in base z and squares them with one transform. A sieve that uses only the primes the factor law allows leaves about 43 in every 100 candidates. The card tests a batch of them with Fermat's test, and the processor proves each one that passes. One batch of 26 minutes gave six primes, and all six are proven. The card was faster than with the roof formula at the same size, but by less than predicted, and that test failed.", "the spiral formula on the graphics card"),
          p("The program `gpu_spiral.py` carries out Section 8.3 on the GPU for the square grid. A residue modulo N is a string of L complex digits in base z. One squaring is one transform of length L modulo p = 2^{64} − 2^{32} + 1: digit k is packed into one word as its real part plus 2^{48} times its imaginary part and multiplied by ψ^{k}, where ψ^{L} is the square root of −1 standing for i, so that the wrap-around is X^{L} = i. After the inverse transform the coefficients are unpacked by rounding to the nearest point of the lattice of Section 8.3 and carried in base z, a carry out of the top coming back at the bottom multiplied by i. The test is Fermat's to base 3, with the exponent N − 1 worked out on the processor and sent over as bits. The verdict needs no big number either: the result is 1 exactly when, after subtracting 1 and carrying fully, every digit is zero, because a fully carried string is smaller in size than z^{L} − i and can be a multiple of it only by being zero. The capacity bound of Section 8.3, with a margin, makes the candidates at one L a finite set, a quarter-ring of the grid: at L = " + fmt(v.L) + ", a² + b² from " + fmt(v.norm_range[0]) + " to " + fmt(v.norm_range[1]) + ", numbers of " + fmt(v.digits[0]) + " to " + fmt(v.digits[1]) + " digits (Figure " + fn("spiral_hunt") + ")."),
          p("The sieve uses the primes p ≡ 1 (mod 4L) below " + (v.sieve_to / 1e9).toFixed(0) + " × 10^{9}, which by Proposition 8.3 are the only primes that can divide N(z) once. Each such p has 2L roots r of r^{2L} = −1; for each of them J = r^{L} is a square root of −1 modulo p, and p divides N(z) exactly when a + bJ ≡ r (mod p) for one of the r, so the candidates on that line are struck. At L = " + fmt(v.L) + " the " + fmt(v.primes_used) + " primes struck " + fmt(v.struck) + " of the " + fmt(v.candidates) + " candidates and left " + fmt(v.left) + "."),
          p("Five tests were fixed in advance (Table " + tn("spiralgpu") + "). Test 39A asked for exact arithmetic and correct verdicts, and passed: " + (t.squarings_L256.pairs - t.squarings_L256.wrong) + " of " + t.squarings_L256.pairs + " squarings at L = 256 and " + (t.squarings_L4096.pairs - t.squarings_L4096.wrong) + " of " + t.squarings_L4096.pairs + " at L = 4,096 map to the ordinary square modulo N, with no carry left unsettled; " + t.verdicts_L16.differ + " of " + fmt(t.verdicts_L16.candidates) + " verdicts at L = 16 (" + t.verdicts_L16.primes + " primes) and " + t.verdicts_L256.differ + " of " + fmt(t.verdicts_L256.candidates) + " on sieved candidates of about " + fmt(t.verdicts_L256.digits) + " digits (" + t.verdicts_L256.primes + " primes) differ from GMP's. Test 39C asked for a correct sieve, and passed: every strike was confirmed as a true divisor, none of " + fmt(v.sample_left_checked) + " candidates left standing has a factor the sieve should have found, and the share left, " + v.share_left.toFixed(4) + ", matches the " + v.predicted_share_left.toFixed(4) + " predicted by the factor law. Test 39E asked for a proof routine without divisions, for speed at this size, and passed: " + pr.proven + " of " + pr.primes + " probable primes of Section 8.4 proven and none of " + pr.composites + " composites. The first runs of 39A and 39C stopped in their own checking code (a check formula that does not apply at some points, and a misnamed function); both were faults of the test harness, fixed and rerun."),
          ...(ratio ? [p("Test 39B failed. It asked for at least 1.3 times the tests per second of the roof formula (Section 7.10) at the same size, with 8,192 candidates at once, each program in a fresh run; the prediction was about 1.5, because the roof needs a transform twice as long. The spiral program ran " + SGRATE.tests_per_second.toFixed(2) + " tests per second at " + fmt(SGRATE.digits) + " digits (" + (1e3 * SGRATE.seconds_per_squaring_step).toFixed(1) + " ms per squaring step), the roof program " + ROOF24.tests_per_second.toFixed(2) + " at " + fmt(ROOF24.digits) + " digits (" + (1e3 * ROOF24.seconds_per_squaring_step).toFixed(1) + " ms): " + ratio.toFixed(2) + " times. The transform is half as long, as planned, but the work around it, packing and unpacking the complex digits and the carries in base z, both with floating-point steps, costs more than the roof's fold. Nothing had been tuned when this test was run" + (S2 ? "; Section 8.9 repeats it after tuning." : ", and whether tuning would reach 1.3 is not known."))] : []),
          p("Test 39D asked for at least one proven prime from one batch of " + fmt(S4.tested) + " sieved candidates at L = " + fmt(S4.L) + ", each confirmed by GMP's Fermat test to base 3, PARI's BPSW test and the curve proof, and passed. The batch, the candidates with the smallest b in the sieved list, took " + fmt(S4.seconds / 60, 1) + " minutes on the GPU (" + S4.tests_per_second.toFixed(2) + " tests per second). " + S4.found_by_gpu + " candidates passed, the prediction having been 5 or 6, and all " + S4.proven + " are proven primes of " + fmt(dmin) + " to " + fmt(dmax) + " digits (Table " + tn("sixprimes") + "). The proofs were the slow part: " + andList(tries.slice().sort((x, y) => x - y).map(String)) + " curves were tried before the right one turned up, " + fmt(Math.min(...mins), 1) + " to " + fmt(Math.max(...mins), 1) + " minutes each on one processor core, several times as long as the search that found them. Section 8.7 removes the search for the curve."),
          ...tbl("sixprimes", "The six proven primes N(z) = |z^{4096} − i|² of test 39D (round 30, the first proof routine with random curves).", ["z", "Digits", "GMP, Fermat base 3", "PARI, BPSW", "Curve proof", "Curves tried", "Minutes"],
            S4.primes.map((x) => [x.a + " + " + x.b + "i", fmt(x.digits), x.gmp_fermat_base_3 ? "pass" : "fail", x.pari_bpsw ? "pass" : "fail", x.curve_proof, String(x.curves_tried), fmt(x.proof_seconds / 60, 1)]),
            [1.0, 0.7, 0.9, 0.7, 0.8, 0.7, 0.6]),
          ...(DATA.spiral_hunt ? figure("spiral_hunt", "fig_spiral_hunt.png", 470, "The candidates of the spiral formula on the grid of z = a + bi: the quarter-rings for L = 4,096 and L = 8,192 after sieving, the batch tested in round 30, and the six proven primes found in it.") : []),
        ];
      })() : [p("Round 30 had not finished when this draft was built.")]),
      sub("8.7. A proof with no search for the curve"),
      ...(SPF && SPF.count && SPF.small ? (() => {
        const c = SPF.count, sm = SPF.small, Ls = ["4", "8", "16"].filter((L) => c[L]);
        const nP = Ls.reduce((t, L) => t + c[L].primes, 0), nOK = Ls.reduce((t, L) => t + c[L].count_equals_norm_power, 0);
        return [
          plain("The first proof routine tried curves y² = x³ − kx with k at random until one had the right number of points. One in four does, and at 24,000 digits each try costs about ten minutes. That inefficiency was ours. A classical theorem says which curve has which count, and for every prime of this family the right one is always the plain curve y² = x³ − x. So the proof needs no search at all.", "no search for the curve"),
          thm("Proposition 8.9 (the plain curve)", "Let L ≥ 4 and let N = N(z) be prime. Then the curve y² = x³ − x has exactly (a² + b²)^{L} points modulo N."),
          proof("By the classical formula for the curves y² = x³ − Dx " + cite("ir") + ", modulo a prime N = ππ̄ ≡ 1 (mod 4) the number of points is N + 1 − χ̄(D)π′ − χ(D)π̄′, where π′ is the associate of π that is ≡ 1 modulo 2 + 2i and χ is the quartic residue symbol modulo π′. Since a ≡ b (mod 2), 1 + i divides z, so (1 + i)^{L} = (2i)^{L/2} divides z^{L}; for L ≥ 4 this gives z^{L} ≡ 0 (mod 4), hence π = z^{L} − i ≡ −i (mod 4) and π′ = iπ = iz^{L} + 1. For D = 1 the count is N + 1 − π′ − π̄′ = Norm(π′ − 1) = Norm(iz^{L}) = (a² + b²)^{L}"),
          p("This is a direct consequence of a classical theorem, and special cases are in print: the numbers p²·16^{n} + 1 in " + cite("rd") + " (Corollary 2.10), and Fermat numbers in the work of Denomme and Savin (as cited in " + cite("asw") + "). What is added here is only the observation that it covers every member of the spiral family. In terms of Proposition 8.7 it says that the neighbour π + i = z^{L} always belongs to the same, untwisted curve."),
          rem("Remark 8.10 (the routine)", "To obtain a point without taking a square root, pick x at random until w = x³ − x has Jacobi symbol +1 modulo N. Then (wx, w²) lies on Y² = X³ − w²X, which for prime N is the plain curve twisted by the square w² and has the same number of points. The point is multiplied by e/q for each prime q dividing a² + b², with e as in Proposition 8.5; the q for which this gives a true point that q times sends to O are kept, and N is proven prime when the full powers of the kept q in e multiply to more than (N^{1/4} + 1)². The argument does not depend on how the curve was chosen: modulo any prime factor r of N the order of the point is a multiple of that product, which cannot exceed (√r + 1)², so r > √N. Points on the axis and the diagonal are proven by the N − 1 test as before (Remark 8.6)."),
          worked("Take z = 1 + 3i and L = 4. Then z² = −8 + 6i and z⁴ = 28 − 96i, so N = 28² + 97² = 784 + 9,409 = 10,193, which is prime, and 10,193 = 16 × 637 + 1 as Proposition 8.3 requires. Here a² + b² = 10 and 10⁴ = 10,000 = 28² + 96². Counting the points of y² = x³ − x modulo 10,193 (with PARI) gives exactly 10,000, with no other curve tried. Since gcd(28, 96) = 4, the largest order of a point is e = 10,000/4 = 2,500, well above (10,193^{1/4} + 1)² ≈ 122, so one good point proves N prime."),
          p("Test 39F was fixed in advance in three parts. Part (i) asked that the plain curve have exactly (a² + b²)^{L} points for every prime of the family among a fixed sample of 3,000 values of z at each of L = 4, 8 and 16, and passed: " + fmt(nOK) + " of " + fmt(nP) + ". Part (ii) asked that the new routine prove the " + sm.primes + " probable primes of test 39E with at most 1.5 curves on average (the old routine needed " + (SG && SG.prooftest ? SG.prooftest.average_curves.toFixed(1) : "about six") + ") and no composite, and passed: " + sm.proven + " of " + sm.primes + " proven with " + sm.average_curves.toFixed(2) + " curves on average and never more than " + sm.most_curves + " (primes on the axis need none), and " + sm.composites_proven + " of " + sm.composites + " composites proven." + (SIX ? " Part (iii) asked that the six primes of Table " + tn("sixprimes") + " be proven again with 9 curves or fewer in total (the old routine used " + S4P.reduce((a, x) => a + x.curves_tried, 0) + "); " + SIX.rows.filter((r) => r.verdict === "PROVEN").length + " of " + SIX.rows.length + " were proven with " + SIX.curves_in_total + " curves in total, " + fmt(Math.min(...SIX.rows.map((r) => r.seconds)) / 60) + " to " + fmt(Math.max(...SIX.rows.map((r) => r.seconds)) / 60) + " minutes each (Figure " + fn("spiral_proofs") + "), and the test " + (SPF.count["39F_i"] && sm["39F_ii"] && SIX["39F_iii"] ? "passed." : "failed.") : " Part (iii), proving the six primes of Table " + tn("sixprimes") + " again with this routine, had not finished when this draft was built.")),
          ...(SIX && DATA.spiral_proofs ? figure("spiral_proofs", "fig_spiral_proofs.png", 500, "The six primes of Table " + tn("sixprimes") + ": curves tried and minutes per proof with the first routine (random curves, test 39D) and with the plain curve (test 39F (iii)).") : []),
        ];
      })() : [p("Test 39F had not finished when this draft was built.")]),
      sub(S8P.length ? "8.8. A proven prime of " + fmt(Math.max(...S8P.map((x) => x.digits))) + " digits" : "8.8. Towards 46,000 digits"),
      ...(SG && SG.sieve_8192 ? (() => {
        const v = SG.sieve_8192;
        const rows = [];
        const v4 = SG.sieve_4096, tt = SG.selftest;
        rows.push(["39A", "Exact arithmetic and verdicts equal to GMP's", "all squarings exact; " + (tt.verdicts_L16.differ + tt.verdicts_L256.differ) + " verdicts differ", tt["39A"] ? "Pass" : "Fail"]);
        rows.push(["39B", "At least 1.3 times the roof formula's tests per second", SGRATE && ROOF24 ? (SGRATE.tests_per_second / ROOF24.tests_per_second).toFixed(2) + " times" : "not run", SGRATE && ROOF24 ? (SGRATE.tests_per_second >= 1.3 * ROOF24.tests_per_second ? "Pass" : "Fail") : "–"]);
        rows.push(["39C", "Sieve at L = 4,096 right", fmt(v4.left) + " of " + fmt(v4.candidates) + " left; share " + v4.share_left.toFixed(4) + " against " + v4.predicted_share_left.toFixed(4), v4["39C"] ? "Pass" : "Fail"]);
        rows.push(["39D", "A proven prime of about 24,000 digits from one batch", S4 ? S4.found_by_gpu + " found, " + S4.proven + " proven" : "not run", S4 ? (S4["39D"] ? "Pass" : "Fail") : "–"]);
        rows.push(["39E", "Proof without divisions: all primes, no composite", SG.prooftest ? SG.prooftest.proven + " of " + SG.prooftest.primes + "; " + SG.prooftest.composites_proven + " composites" : "not run", SG.prooftest ? (SG.prooftest["39E"] ? "Pass" : "Fail") : "–"]);
        rows.push(["39F", "The plain curve: (i) counts, (ii) at most 1.5 curves, (iii) the six with at most 9 curves", SPF && SPF.small ? "(i) and (ii) passed; (iii) " + (SIX ? SIX.curves_in_total + " curves in total" : "not finished") : "not run", SIX && SPF.count["39F_i"] && SPF.small["39F_ii"] ? (SIX["39F_iii"] ? "Pass" : "Fail") : "–"]);
        rows.push(["40A", "Sieve at L = 8,192 right", fmt(v.left) + " of " + fmt(v.candidates) + " left; share " + v.share_left.toFixed(4) + " against " + v.predicted_share_left.toFixed(4), v["39C"] ? "Pass" : "Fail"]);
        rows.push(["40B", "A proven prime of at least 44,000 digits", S8 ? S8.found_by_gpu + " found, " + S8.proven + " proven" : "not finished", S8 ? (S8["40B"] ? "Pass" : "Fail") : "–"]);
        if (S2) {
          const d2 = S2["41D"], t2 = S2.selftest, g2 = S2.again;
          rows.push(["41A", "Tuned arithmetic exact, with and without the multiplication by 3", "800 steps, " + S2WRONG + " wrong", t2["41A"] ? "Pass" : "Fail"]);
          rows.push(["41B", "Tuned verdicts equal to GMP's", (t2.verdicts_L16.differ + t2.verdicts_L256.differ) + " of " + fmt(t2.verdicts_L16.candidates + t2.verdicts_L256.candidates) + " differ", t2["41B"] ? "Pass" : "Fail"]);
          rows.push(["41C", "The proven primes found again; verdicts equal to the untuned routine's", "all " + (g2.L4096.proven_primes_in_the_sample + g2.L8192.proven_primes_in_the_sample) + " found; " + (g2.L4096.verdicts_that_differ + g2.L8192.verdicts_that_differ) + " of " + (g2.L4096.candidates + g2.L8192.candidates) + " differ", g2["41C"] ? "Pass" : "Fail"]);
          rows.push(["41D", "Tuned at least 1.15 times the untuned and 1.3 times the roof formula", d2.tuned_over_untuned.toFixed(2) + " and " + d2.tuned_over_roof.toFixed(2) + " times", d2["41D"] ? "Pass" : "Fail"]);
        }
        return [
          plain("Round 31 doubles the power to L = 8,192. The quarter-ring of candidates then lies just inside the one of round 30, and its numbers have about 46,000 digits, longer than any prime proven in this report so far. The program is the same; only the proof on the processor uses the plain curve of Section 8.7.", "46,000 digits"),
          p("Test 40A repeated the three checks of 39C at L = 8,192 and passed: " + fmt(v.candidates) + " candidates with a² + b² from " + fmt(v.norm_range[0]) + " to " + fmt(v.norm_range[1]) + ", numbers of " + fmt(v.digits[0]) + " to " + fmt(v.digits[1]) + " digits; the " + fmt(v.primes_used) + " primes ≡ 1 (mod " + fmt(4 * v.L) + ") below 4 × 10^{9} struck " + fmt(v.struck) + " of them, every strike a true divisor; none of " + fmt(v.sample_left_checked) + " left standing has such a factor; the share left, " + v.share_left.toFixed(4) + ", matches the predicted " + v.predicted_share_left.toFixed(4) + "; " + fmt(v.left) + " candidates remain."),
          p("Test 40B asks for at least one proven prime of at least 44,000 digits from one batch of 8,192 candidates, every candidate that passes on the GPU being confirmed by GMP's Fermat test to base 3 and PARI's BPSW test and proven by the curve proof; the prediction was about 3 in the batch, with roughly a 1 in 20 chance of none. Before the hunt started its processor stage was changed to the routine of Section 8.7, because proofs with random curves would have taken several hours each at this size; the first start, with the old routine, was stopped during the sieve, before anything had been tested. "
            + (S8 ? "The batch took " + fmt(S8.seconds / 60) + " minutes on the GPU (" + S8.tests_per_second.toFixed(2) + " tests per second). " + S8.found_by_gpu + " candidate" + (S8.found_by_gpu === 1 ? "" : "s") + " passed and " + S8.proven + " " + (S8.proven === 1 ? "is" : "are") + " proven" + (S8P.length ? ": N(z) = |z^{8192} − i|² for " + andList(S8P.map((x) => "z = " + x.a + " + " + x.b + "i (" + fmt(x.digits) + " digits)")) : "") + ". The criterion " + (S8["40B"] ? "was met." : "failed.")
                + (S8P.length ? " " + (S8P.length === 1 ? "Its proof" : "Each proof") + " used " + andList([...new Set(S8P.map((x) => x.curves_tried))].map(String)) + " curve" + (S8P.every((x) => x.curves_tried === 1) ? "" : "s") + " and took " + andList(S8P.map((x) => fmt(x.proof_seconds / 60))) + " minutes on one processor core." : "")
                + (S8.found_by_gpu < 3 ? " The count is below the prediction of about 3. With 3 expected, " + (S8.found_by_gpu === 0 ? "none" : "one or none") + " is an outcome of ordinary chance (about one batch in " + (S8.found_by_gpu === 0 ? "twenty" : "five") + "), so it is not evidence against the estimated density, but one batch does not confirm that density at this size either." : "")
              : S8F ? "The GPU stage has finished: " + S8F.found.length + " candidate" + (S8F.found.length === 1 ? "" : "s") + " of " + fmt(S8F.tested) + " passed. The confirmations and proofs on the processor had not finished when this draft was built."
              : "The hunt had not finished when this draft was built.")),
          ...tbl("spiralgpu", "Tests of the spiral formula on the graphics card (rounds 30 to 32; `gpu_spiral.py`, `spiral_proof.py`, `gpu_spiral2.py`).", ["Test", "Question", "Outcome", "Verdict"], rows, [0.5, 2.3, 2.1, 0.5]),
        ];
      })() : [p("Round 31 had not finished when this draft was built.")]),
      ...(S2 ? (() => {
        const d = S2["41D"], r = S2.rate, t = S2.selftest, g = S2.again;
        return [
          sub("8.9. The arithmetic, tuned"),
          plain("Test 39B had failed: the spiral program was faster than the roof formula's, but by less than its pass mark. Round 32 tuned it. The program was sweeping over the same digits more often than it needed to, and three of those sweeps were folded into their neighbours. Nothing in the mathematics changed and the verdicts are the same. The tuned program is " + d.tuned_over_untuned.toFixed(2) + " times as fast as before and " + d.tuned_over_roof.toFixed(2) + " times as fast as the roof formula at the same size.", "tuning"),
          p("Per digit, one squaring step of `gpu_spiral.py` moved about 160 bytes through the GPU's memory: packing the digits into words (16), six transform passes (96), unpacking (16), carrying (16), and, on the steps where the exponent bit is set, a multiplication by 3 and a second carry (32, so 16 on average). At the measured rate that is about half of what the card's memory can move, which suggested that memory traffic, not arithmetic, was the limit. The program `gpu_spiral2.py` makes three changes: the digits are packed inside the first pass of the forward transform; they are unpacked inside the last pass of the inverse transform; and the multiplication by 3 is done inside the carry pass that follows the squaring, each coefficient being tripled as it is read. That leaves about 112 bytes per digit."),
          p("Four tests were fixed before the program was changed (Table " + tn("spiralgpu") + "). Test 41A: at L = 256 and L = 4,096, 200 digit strings each, one squaring and one squaring followed by the multiplication by 3 were compared with ordinary arithmetic modulo N; " + S2WRONG + " of the 800 results differ and no carry was left unsettled. Test 41B: on the samples of 39A, " + t.verdicts_L16.differ + " of " + fmt(t.verdicts_L16.candidates) + " verdicts at L = 16 and " + t.verdicts_L256.differ + " of " + fmt(t.verdicts_L256.candidates) + " at L = 256 differ from GMP's. Test 41C: among " + g.L4096.candidates + " candidates at L = 4,096 holding the six proven primes of Table " + tn("sixprimes") + ", exactly those " + g.L4096.passed_tuned + " pass, and among " + g.L8192.candidates + " at L = 8,192 holding z = 526 + 24i, it alone passes; " + (g.L4096.verdicts_that_differ + g.L8192.verdicts_that_differ) + " of the " + (g.L4096.candidates + g.L8192.candidates) + " verdicts differ from the untuned routine's."),
          p("Test 41D timed three programs at L = 4,096 with 8,192 candidates at once, 90 seconds each after a warm-up, each in a fresh process on the same day: the untuned spiral ran " + d.untuned.toFixed(2) + " tests per second (" + (1e3 * r.old_4096.seconds_per_squaring_step).toFixed(1) + " ms per squaring step), the tuned spiral " + d.tuned.toFixed(2) + " (" + (1e3 * r.new_4096.seconds_per_squaring_step).toFixed(1) + " ms) and the roof formula " + d.roof.toFixed(2) + " (" + (1e3 * r.roof_4096.seconds_per_squaring_step).toFixed(1) + " ms). The tuned routine is " + d.tuned_over_untuned.toFixed(2) + " times the untuned (pass mark 1.15) and " + d.tuned_over_roof.toFixed(2) + " times the roof formula (pass mark 1.3, the mark that 39B missed), so the test " + (d["41D"] ? "passed" : "failed") + " (Figure " + fn("spiral_tuned") + ")." + (r.new_8192 && r.old_8192 ? " At L = 8,192 the rates are " + r.new_8192.tests_per_second.toFixed(2) + " against " + r.old_8192.tests_per_second.toFixed(2) + ", " + (r.new_8192.tests_per_second / r.old_8192.tests_per_second).toFixed(2) + " times." : "") + " The prediction, 1.2 to 1.35 times, was too low. The count of bytes fell by about 30 per cent, which by itself allows at most 1.43 times, so the three passes removed were costing more than their share of bytes; why has not been measured. Test 39B remains a failure of the program as it then was."),
          ...figure("spiral_tuned", "fig_spiral_tuned.png", 480, "Tests per second with 8,192 candidates at once: the roof formula, the spiral program of round 30 and the tuned spiral program of round 32, at about 24,000 digits (left), and the two spiral programs at about 46,000 digits (right)."),
        ];
      })() : []),
      sub(S2 ? "8.10. Prior work" : "8.9. Prior work"),
      ...(() => {
        const F = SP["36F"], B = SP["36B"];
        return [
          p("Two searches were made after the tests: two targeted searches in round 27, and then a deeper search by a separate agent, whose notes, with the queries and sources tried for each point, are in `research/10_spiral_prior_art.md`. Its verdicts are as follows. __The family__, with the exponent fixed and the base running over the grid: NOT FOUND. Only slices of it are in print: a^{2L} + 1, which is our axis; Gaussian Mersenne norms and the sequence of exponents m for which (1 + i)^{m} − i is prime, where the base is fixed and the exponent varies; and the rational-base slice of the triangular sibling. __The proof__: PARTLY. The mechanism is Theorem 2.3 of Abatzoglou, Silverberg, Sutherland and Wong " + cite("asw") + ", which covers numbers Norm(1 + γα^{k}); our N(z) is of that form with γ = i, α = z and k = L. Their deterministic version restricts the base, and their Remarks 4.11 and 4.12 treat the choice of base as an open obstacle. Earlier work goes back to Bosma, to Chudnovsky and Chudnovsky and to Gross, with tests for particular sequences by Denomme and Savin, by Tsumura, and by Gurevich and Kunyavskiĭ (all as cited in " + cite("asw") + "). __The arithmetic__: PARTLY. Every ingredient has a precedent (right-angle convolution, digits nearest to zero modulo a Gaussian integer, moduli written as polynomials in a base, 2^{48} as a square root of −1 modulo 2^{64} − 2^{32} + 1); the combination was not found. __The siblings__: PARTLY. The known cases all have a rational or a fixed base."),
          p("Three corrections followed, and are made in this report. First, plentiful is not ours alone. The two-base generalised Fermat numbers a^{2ⁿ} + b^{2ⁿ} studied by Björn and Riesel " + cite("bjorn") + " are an older two-variable family at a fixed exponent." + (F && B ? " In the size range of test 36B (values up to 2,000^{16}) the family a^{16} + b^{16} has " + fmt(F.primes) + " primes among " + fmt(F.candidates) + " candidates, richness " + F.richness.toFixed(2) + ", against the spiral formula's " + fmt(B.spiral_primes) + ", richness " + B.spiral_richness.toFixed(2) + " (Figure " + fn("family_compare") + "). The spiral formula gives about " + (B.spiral_primes / F.primes).toFixed(1) + " times as many, not a thousand times: the factor " + fmt(B.times_as_many_primes) + " of test 36B is against the one-variable shape only." : "") + " What separates the spiral formula from the two-base family, as far as the search found, is the proof. Second, Proposition 8.5 does not apply when z is a rational integer or a rational multiple of 1 + i: z^{L} is then a rational integer and e is too small. Remark 8.6 handles these numbers by the classical N − 1 proof, and the form of Theorem 2.3 of " + cite("asw") + ", which uses an annihilator in Z[i] in place of an integer order, covers them as well. Third, one transform word per complex digit needs the coefficient bound of Section 8.3."),
          ...(DATA.family_compare ? figure("family_compare", "fig_family_compare.png", 500, "Primes with values up to 2,000^{16} in three families at the same exponent: the one-variable shape, the two-base family of Björn and Riesel, and the spiral formula (tests 36B and 36F; logarithmic axis).") : []),
          p("Not read: several sources behind paywalls or logins (among them the full texts of Chudnovsky and Chudnovsky, of Denomme and Savin and of Bosma's report), two theses that could not be found online, and one forum thread whose title suggests it may be relevant. The outcome is a negative result from public sources and not a claim of novelty. The people best placed to settle the question are the authors of " + cite("asw") + "."),
        ];
      })(),
    ];
  })() : [p("Not yet run.")]),

  sec("9. Limitations and open questions"),
  ...bullets([
    "For A_{69} only an interval valid under ERH is known (Proposition 4.2). Its class number has not been computed; the computation had run for more than eight hours without finishing and may be out of reach of general-purpose software. Proposition 4.2 is quoted from " + cite("trw") + ", where its proof is only sketched, and our use of it has not been checked independently.",
    "The constants for the cubic, quartic and quintic families are numerical. Certifying them requires class numbers of cyclic fields of degree 3 to 5.",
    "All certified values assume GRH.",
    "Woven polynomials are generalised Swinnerton-Dyer polynomials, a fact our literature searches missed; their use for large Bateman–Horn constants has not been reviewed by a specialist and has been checked only by limited searches. For the roof formula a brief search (about ten queries) found every ingredient well documented, namely primes 2^{q} − c with small c in cryptography " + cite("solinas") + " and batch probable-prime testing on GPUs, but no use of a polynomial offset chosen to avoid small primes and no use of the fold reduction in GPU batch testing. That search was shallow.",
    "The sieve of Section 7.4 stops at 10^{9} because its primes are held as 32-bit numbers. Only the large Proth-type program (to 10^{13}, Section 7.7) and the roof program of Section 7.10 (to 10^{12}) continue beyond that. The programs for n² + n + A and for the woven polynomials still use the old sieve.",
    "Below about 1,000 digits the Proth-type variant is slower than the roof formula and has not been tuned; the tuning of Section 7.6 concerns the large sizes only. At those sizes the reduction after each squaring has not been tuned, the size at which transform squaring overtakes Karatsuba squaring has not been located, and the roof formula itself has the transform squaring only in the program of Section 7.10, whose rate has been measured at 30,209 digits only.",
    "The speed comparisons are with our own earlier programs and with GMP. No comparison has been made with the specialised programs used in distributed prime searches, which have had many years of optimisation; we do not claim to be faster than they are (Section 7.12).",
    (PB ? "The proven primes of 10,019 digits" + (P30 ? " and " + fmt(P30.digits) + " digits" : "") + " are of the special Proth shape of Section 7.5. " + (EC ? "The largest output of the roof formula itself that has been proven has " + fmt(EC.top.digits) + " digits (by ECPP, Section 7.11); the roof primes of 10,019 digits are probable primes only. With the installed prover on one thread a proof at that size is extrapolated to take " + EC.f.days_from_fit.toFixed(0) + " to " + EC.f.days_from_last_two.toFixed(0) + " days; a faster prover, or several threads, would be needed, and neither has been tried." : "The largest outputs of the roof formula itself are probable primes only.") + (RN30_OK.length ? " The roof primes of " + fmt(RN30.digits) + " digits (Section 7.10) are probable primes only." : "") : "The largest outputs (10,019 digits) are probable primes only."),
    ...(SP ? ["The spiral formula (Section 8) has been run on the graphics card only on the square grid, in one batch at each of two sizes" + (S8 ? "" : ", the second unfinished when this draft was built") + ". " + (S2 ? "Its first speed test failed and its second, after tuning, passed (Section 8.9); both compare it only with our own roof program." : "Its program is untuned and its one speed test failed (" + (SGRATE && ROOF24 ? (SGRATE.tests_per_second / ROOF24.tests_per_second).toFixed(2) + " times the roof formula's, against a pass mark of 1.3" : "not measured") + ").") + " Its sieve covers only the primes p ≡ 1 (mod 4L) below 4 × 10^{9}, and its candidates at one L form a finite quarter-ring set by the capacity bound. Each proof costs one curve multiplication on the processor (Section 8.7), which at 44,589 digits took about half an hour. Its proof step was wrong in its first form (Remark 8.6). The neighbour rule of Section 8.5 was checked on primes of 12 to 20 digits and the sibling formulas proven up to 230 digits; no arithmetic for the grids other than the square one exists, and the claim of nine sibling grids was wrong (Remark 8.8)."] : []),
    "The runtime compiler fails on one kernel source at exactly 11 limbs; the program uses 12 limbs there, at some cost near 100 digits.",
    "Open: how large can the least completely split prime of a multiquadratic field of degree 2^{k} be made, as a function of its discriminant, by a covering search of this kind, and how does the result compare with the bounds of " + cite("fiori") + "?",
    "Open: a source of candidates that is both rich before sieving and cheap to test. By Section 6 this would not raise the yield per test; it would only shorten the sieve.",
  ]),

  sec("10. A request for independent checking"),
  p("This work was done outside any institution and has not been refereed. The author would be grateful to any reader who checks a part of it. The claims that most need checking are listed below in order of importance, with what is needed to check each one and the outcome that would confirm or refute it. The programs and all result files are public at https://github.com/Neon-Sparks/prime-rich-polynomials, and corrections can be reported through the issue tracker there."),
  ...steps([
    "**The interval for A_{69} (Proposition 4.2).** (a) Is the bound of " + cite("trw") + " quoted correctly, and does it apply as stated to the Kronecker symbol modulo |D| = 4A_{69} − 1, a 70-digit modulus that need not be prime? In " + cite("trw") + " the modulus is a prime, and the proof is given only in outline, with reference to " + cite("bach") + ". The functions G and H exactly as we used them are written out in Appendix G. (b) Recompute the interval. The file `verify_bach.gp`, about forty lines of PARI/GP that share nothing with our GPU program, does this from the primes below 2 × 10^{7} in about a minute and gives 5.7587 < C(D) < 5.9271; the GPU program with T = 5 × 10^{8} gives " + (b69 ? b69.C_low.toFixed(5) + " < C(D) < " + b69.C_high.toFixed(5) : "a narrower interval") + ". (c) Compute the class number of D = 1 − 4A_{69} (A_{69} is in Appendix A). Proposition 4.1 then gives C(D) exactly, and a value outside our interval would show that we have made a mistake.",
    "**Is a larger constant known?** We compared with " + cite("jw") + " and found nothing later, but our searches were limited. A reference to any polynomial n² + n + A with a larger established C(D) would settle the matter.",
    "**Woven polynomials (Section 5).** They are generalised Swinnerton-Dyer polynomials; has this construction already been used as a source of large Bateman–Horn constants? The values can be rechecked from Appendix B, which lists the discriminant, class number and regulator of every quadratic subfield; formula (" + en("wovenL") + ") needs in addition only the root counts of F modulo primes below 10^{6}.",
    "**The roof formula (Section 7.2).** Has a polynomial offset below a power of two, chosen to avoid small prime factors, been used before to produce primes?",
    ...(SP ? ["**The spiral formula (Section 8).** Is the family N(z) = |z^{L} − i|², with L fixed and z running over the Gaussian integers, already known? Is Proposition 8.5 correct as stated, and is Remark 8.6 right about the largest order of a point? `python formulas/spiral_lab.py all` repeats the small-number tests on a CPU, with PARI and no graphics card, and `python formulas/neighbour_lab.py all` the tests of the neighbour rule and the sibling grids. Is Proposition 8.9 right as stated? `python formulas/spiral_proof.py count` checks it on small primes, and `python formulas/spiral_proof.py six` proves the six primes of Table " + (S4 ? tn("sixprimes") : "") + " again on a CPU."] : []),
    "**The primes.** The fifty 1,002-digit numbers of Section 7.2 were proved prime with PARI, but no certificates were kept" + (EC ? "; a certificate has since been made for one of them (Section 7.11). The 2,004-digit roof prime " + ecForm(EC.top) + " of Section 7.11 is proven by ECPP, and its certificate is in the result files (`results/ecpp_cert_" + EC.top.bits + ".json`); PARI's `primecertisvalid`, or `python checks/ecpp_time.py check " + EC.top.bits + "`, checks it" : "") + ". The 10,019-digit numbers 2^{33280} − c of Appendix A" + (RN30_OK.length ? ", and those of " + fmt(RN30.digits) + " digits," : "") + " are probable primes only; a proof for one of them would be welcome. The numbers of Section 7.5 are proven by Proth's theorem, and each proof can be repeated with one modular exponentiation. All lists are in the result files.",
  ]),
  p("A negative report is as useful as a positive one. If any of the points above turns out to be wrong, the corresponding claim will be withdrawn in the next version of this report."),

  sec("References"),
  p("Items marked * were consulted during the project, in full or in the part cited. Bibliographic details were checked against publisher and arXiv records on 1 December 2026, with three exceptions: Cohen's preprint, the volume and page of Proth's note, and the Karatsuba–Ofman translation could not be confirmed from a primary source. The entries for Enge's preprint, for Abatzoglou, Silverberg, Sutherland and Wong (read in full during the deeper search of Section 8.9), and for Björn and Riesel were added later, from the project notes, and were not checked in this way. The attribution of Swinnerton-Dyer polynomials to an example of H. P. F. Swinnerton-Dyer reported by Berlekamp follows the usual account; Berlekamp's paper was not consulted, and its page numbers are as usually cited. The entry for Ireland and Rosen is the standard source for the point count of y² = x³ − Dx and was not consulted for this report; the entry for Ruiz Duarte was read during the deeper search of Section 8.9 and added from its notes.", { run: { size: 19 } }),
  ...REFS.map((r, i) => new Paragraph({
    children: runs(`[${i + 1}]  ${r[1]}`, { size: 20 }), indent: { left: 500, hanging: 500 }, spacing: { after: 60 },
  })),

  // ---------- appendices ----------
  sec("Appendix A. Constants"),
  p("**A_{69}** (every prime up to 131 forced; C = 5.84198):"),
  mono("103475563514804804043134778389755166858052043658154740914966895410781"),
  p("**A_{182}** (every prime up to 401 forced; C = 6.29257):"),
  mono(DATA.a182),
  p("**Woven polynomial, k = 3, 57 digits** (constants 247757, 9928954, 25953312847774; multipliers 1, 1, 2): coefficients of x⁸ down to the constant term."),
  ...DATA.poly8.map((c) => mono(c)),
  p("**The polynomial of largest published C(D)** " + cite("jw") + ", C(D) = 5.65726388:"),
  mono("n² + n − 33251810980696878103150085257129508857312847751498190349983874538507313"),
  ...(T ? [
    p("**Roof formula at 1,002 digits.** A = " + T.a + ". The fifty outputs proved prime by PARI are 2^{3328} − c for the values of c stored in `results/gpu_under_titanic.json`; the largest has c = 48018522323314757."),
  ] : []),
  ...(big10k && big10k.primes ? [
    p("**Probable primes of 10,019 digits.** 2^{33280} − c with c = n² + n + A, A = " + big10k.a + ", for the following c. Each passed the base-3 Fermat test on the GPU and again in Python."),
    ...big10k.prime_c_values.map((c) => mono("c = " + c)),
  ] : []),
  ...(KFIND ? [
    p("**Further probable primes of 10,019 digits** (Section 7.4; same A, deep sieve and Karatsuba squaring). Each passed the base-3 Fermat test on the GPU and again in PARI."),
    ...KFIND.c_values.map((c) => mono("c = " + c)),
  ] : []),
  ...(RN ? (() => {
    const listed = new Set([...(big10k && big10k.prime_c_values ? big10k.prime_c_values : []), ...(KFIND ? KFIND.c_values : [])]);
    const extra = RN.crosscheck.found.filter((c) => !listed.has(c));
    return extra.length ? [p("**Further probable primes of 10,019 digits** (Section 7.10; same A, transform squaring). Each passed the base-3 Fermat test on the GPU and again in PARI."), ...extra.map((c) => mono("c = " + c))] : [];
  })() : []),
  ...(S4P.length ? [
    p("**Proven primes of the spiral formula** (Sections 8.6 and 8.8). N(z) = |z^{L} − i|² for the following z."),
    ...S4P.map((x) => mono("L = 4096, z = " + x.a + " + " + x.b + "i  (" + fmt(x.digits) + " digits)")),
    ...S8P.map((x) => mono("L = 8192, z = " + x.a + " + " + x.b + "i  (" + fmt(x.digits) + " digits)")),
  ] : []),
  ...(RN30_OK.length ? [
    p("**Probable primes of " + fmt(RN30.digits) + " digits** (Section 7.10). 2^{" + RN30.bits + "} − c with c = n² + n + A, A = " + RN30.A + ", for the following c. Each passed the base-3 Fermat test on the GPU, and GMP's Fermat test to base 3 and PARI's BPSW test on the CPU."),
    ...RN30_OK.map((x) => mono("c = " + x.c)),
  ] : []),

  sec("Appendix B. Class-number data for the woven polynomials"),
  p("From PARI's `quadclassunit` (GRH assumed): d is the fundamental discriminant, h the class number, R the regulator (for d > 0)."),
  ...DATA.certified_full.flatMap((r) => [
    p(`**${r.label[0].toUpperCase() + r.label.slice(1)}.** Constants ${r.constants.join(", ")}; multipliers ${r.multipliers.join(", ")}. C(F) = ${r.C_class_number.toFixed(4)} by (${en("wovenL")}); the product to 10^{6} is ${r.C_product_1e6.toFixed(4)}.`),
    ...plainTable(["d", "h", "R", "L(1, χ_{d})"], r.fields.map((f) => [f.d, f.h, f.R, f.L1]), [2.4, 1.3, 0.9, 0.8], { size: 16 }),
  ]),

  sec("Appendix C. Register of pre-registered tests"),
  p("Each test's criterion and prediction were written before the run. Tests that only report a quantity are omitted; they are described in the text."),
  ...plainTable(["Test", "Question", "Verdict", "Key figure"], REG, [0.4, 2, 0.5, 2.6], { size: 16 }),

  sec("Appendix D. Reproducing the results"),
  p("Install once (Windows, Python 3.13, an NVIDIA card with a current driver):"),
  ...code(["pip install numpy cupy-cuda12x[ctk] cypari pillow matplotlib gmpy2"]),
  p("Run each command from the project folder; the programs are kept in four folders (formulas, gpu, checks, tools), listed in FILES.md. Every program checks its own criterion and prints PASS or FAIL; results are written to the `results` folder. Searches that are stopped by the clock, or that use a random seed, need not return the same polynomial twice; the polynomials reported here are stored in the result files and can be re-scored exactly. The searches for primes can also be started from a local control panel (`Start control panel.bat`, described in `panel/README.md`); it runs the same programs, serves only the computer it runs on, and was tested on one graphics card only, an RTX 4070 with 12 GB. The woven polynomials are not offered there, because no program of ours produces primes from them on demand."),
  ...plainTable(["Result", "Command", "Output in results/"], [
    ["Section 3, checks", "python gpu/gpu_quadratics.py selftest", ""],
    ["Table " + tn("engine") + ", sweeps", "python gpu/gpu_quadratics.py run 47 ; python gpu/gpu_quadratics.py run 53", "gpu_level47.json, gpu_level53.json"],
    ["Table " + tn("engine") + ", forced primes", "python gpu/gpu_quadratics.py forced 131 10 ; python gpu/gpu_quadratics.py forced 401 10", "gpu_forced131_seed0.json, gpu_forced401_seed0.json"],
    ["Table " + tn("cert"), "python checks/certify.py 41 132874279528931 3399714628553118047 7973353767905339111", ""],
    ...(BACH ? [["Table " + tn("bach"), "python checks/bach_bound.py", "bach_bound.json"], ["Independent check of Table " + tn("bach") + " (PARI/GP only)", "gp -q checks/verify_bach.gp", ""]] : []),
    ["Independent check of the A_{69} product", "python checks/check_constant.py 103475563514804804043134778389755166858052043658154740914966895410781", ""],
    ["Independent check of any C(D)", "python checks/check_constant.py A [LIMIT]", ""],
    ["Table " + tn("ladder"), "python formulas/families.py ; python formulas/cubic3d.py", "families_summary.json, cubic3d_summary.json"],
    ["Table " + tn("sweeps"), "python gpu/gpu_families.py selftest ; python gpu/gpu_families.py run 3 ; run 4 ; run 5", "gpu_family3.json, gpu_family4.json, gpu_family5.json"],
    ["Section 5.1", "python formulas/sixd.py", "sixd_summary.json"],
    ["Table " + tn("woven") + ", CPU rows", "python formulas/woven.py ; python formulas/woven2.py", "woven_summary.json, woven_pursuit.json"],
    ["Table " + tn("woven") + ", GPU rows", "python gpu/gpu_woven.py 2 ; python gpu/gpu_woven.py 3 ; python gpu/gpu_woven.py 3 1e15 ; python gpu/gpu_woven.py 4", "gpu_woven2.json, gpu_woven3.json, gpu_woven4.json"],
    ["Table " + tn("woven") + ", class-number values; Appendix B", "python checks/certify_woven.py", "certify_woven.json"],
    ["Tables " + tn("glance") + ", " + tn("sieve") + ", " + tn("sievespeed"), "python checks/sieve_compare.py", "sieve_compare.json"],
    ["Section 6, CPU benchmark", "python formulas/primetool.py bench", "benchmark.json"],
    ["Table " + tn("factory"), "python gpu/gpu_factory.py selftest ; python gpu/gpu_factory.py bench", "gpu_factory.json"],
    ["Table " + tn("roof"), "python gpu/gpu_under.py selftest ; python gpu/gpu_under.py bench", "gpu_under.json"],
    ["Table " + tn("sqr") + "; 1,002 digits", "python gpu/gpu_under.py titanic 20", "gpu_under_titanic.json"],
    ["Table " + tn("proth"), "python gpu/gpu_proven.py selftest ; python gpu/gpu_proven.py bench", "gpu_proven.json"],
    ["Tables " + tn("big") + ", " + tn("fft"), "python gpu/gpu_big.py bench ; python checks/check_big.py", "gpu_big.json, check_big.json"],
    ...(DEEP ? [["Table " + tn("deep"), "python gpu/gpu_deep.py selftest ; python gpu/gpu_deep.py bench", "gpu_deep.json"]] : []),
    ...(KARA ? [["Table " + tn("kara") + "; Section 7.4", "python gpu/gpu_kara.py tune ; python gpu/gpu_kara.py bench ; python gpu/gpu_kara.py find 1040 5", "gpu_kara.json, gpu_kara_find1040.json"]] : []),
    ...(RACE ? [["Tables " + tn("race") + ", " + tn("repeat"), "python checks/cpu_race.py race ; python checks/cpu_race.py repeat", "cpu_race.json, repeat_timings.json"]] : []),
    ["Table " + tn("poly"), "python gpu/gpu_factory.py selftest-poly ; python gpu/gpu_factory.py bench-poly ; python gpu/gpu_factory.py bench-woven", "gpu_factory_poly.json, gpu_factory_woven.json"],
    ["Appendix F.2, Riesel plane", "python formulas/riesel_plane.py", "riesel_summary.json"],
    ["Appendix F.2, walk", "python formulas/primewalk.py", "primewalk_summary.json"],
    ["Table " + tn("tuples"), "python formulas/tuples.py selftest ; python formulas/tuples.py race ; python formulas/tuples.py estimate K DIGITS", "tuples_race.json"],
    ["Table " + tn("mirror"), "python gpu/gpu_mirror.py selftest ; python gpu/gpu_mirror.py bench", "gpu_mirror.json"],
    ...(PB ? [["Section 7.5, large sizes", "python gpu/gpu_proven_big.py selftest ; python gpu/gpu_proven_big.py hunt 1040 ; python gpu/gpu_proven_big.py hunt 3136 1 120 4096 ; python gpu/gpu_proven_big.py rate 10496 8192 120", "gpu_proven_big1040.json, gpu_proven_big3136.json, gpu_proven_big_rate.json"]] : []),
    ...(TUNE && TGAIN ? [["Table " + tn("tune"), "python gpu/tune_proven.py one NL BATCH KBASE LOCALN TPB SECONDS", "tune_proven.json"]] : []),
    ...(TR ? [["Table " + tn("trillion"), "python gpu/gpu_trillion.py selftest ; python gpu/gpu_trillion.py run 1e13 ; python gpu/gpu_trillion.py hunt 1040", "gpu_trillion_1e13.json, gpu_proven_big1040_sieved.json"]] : []),
    ...(NTT && TR ? [["Table " + tn("ntt"), "python gpu/gpu_ntt.py selftest ; python gpu/gpu_ntt.py bench ; python gpu/gpu_proven_ntt.py selftest ; python gpu/gpu_proven_ntt.py rate 10496 8192 90", "gpu_ntt.json, gpu_proven_ntt_rate.json"]] : []),
    ...(RN ? [["Table " + tn("roofntt"), "python gpu/gpu_roof_ntt.py selftest ; python gpu/gpu_roof_ntt.py crosscheck ; python gpu/gpu_roof_ntt.py rate 3136 ; python gpu/gpu_roof_ntt.py sievetest ; python gpu/gpu_roof_ntt.py prepare 3136 ; python gpu/gpu_roof_ntt.py hunt 3136", "gpu_roof_ntt.json, gpu_roof_ntt3136.json"]] : []),
    ...(ECPP ? [["Table " + tn("ecpp"), "python checks/ecpp_time.py one 1024 ; python checks/ecpp_time.py one 2048 ; python checks/ecpp_time.py one 3328 ; python checks/ecpp_time.py one 6656 ; python checks/ecpp_time.py fit ; python checks/ecpp_time.py check 6656", "ecpp_time.json, ecpp_cert_3328.json, ecpp_cert_6656.json"]] : []),
    ...(SP ? [["Table " + tn("spiral") + (SPM ? ", Figure " + fn("spiral") : ""), "python formulas/spiral_lab.py all ; python formulas/spiral_lab.py 36D ; python formulas/spiral_lab.py 36D3 ; python formulas/spiral_lab.py 36D4", "spiral_lab.json"]] : []),
    ...(WH ? [["Section 7.8" + (DATA.wheel_figure ? ", Figure " + fn("wheel") : ""), "python gpu/gpu_wheel.py selftest ; python gpu/gpu_wheel.py count 1e12 ; python gpu/gpu_wheel.py time old ; python gpu/gpu_wheel.py time new ; python gpu/gpu_wheel.py downstream", "gpu_wheel.json"]] : []),
    ...(NBOK ? [["Table " + tn("neighbour") + ", Figures " + fn("grids") + " and " + fn("proof_curves"), "python formulas/neighbour_lab.py all", "neighbour_lab.json"]] : []),
    ...(SG ? [["Tables " + (S4 ? tn("sixprimes") + ", " : "") + (SG.sieve_8192 ? tn("spiralgpu") : "") + "; Sections 8.6 and 8.8", "python gpu/gpu_spiral.py selftest ; python gpu/gpu_spiral.py prooftest ; python gpu/gpu_spiral.py rate 4096 8192 ; python gpu/gpu_roof_ntt.py rate 2496 ; python gpu/gpu_spiral.py sieve 4096 ; python gpu/gpu_spiral.py hunt 4096 8192 ; python gpu/gpu_spiral.py sieve 8192 ; python gpu/gpu_spiral.py hunt 8192 8192", "gpu_spiral.json, gpu_spiral4096.json, gpu_spiral8192.json"]] : []),
    ...(SPF ? [["Section 8.7", "python formulas/spiral_proof.py count ; python formulas/spiral_proof.py small ; python formulas/spiral_proof.py six", "spiral_proof.json"]] : []),
    ["Figures and this document", "cd report ; python make_figures.py ; node build_paper.js", "report/"],
  ], [1.3, 2.3, 1.2], { size: 16, mono: [1] }),

  sec("Appendix E. Files"),
  ...plainTable(["File", "Contents"], [
    ["TESTS.md", "Every test: criterion, prediction, result, and corrections made along the way"],
    ["FILES.md", "Every program, the folder it is in (formulas, gpu, checks, tools), and what it does"],
    ["Start control panel.bat, panel/", "A local control panel in the browser: choose a method and a size, see an estimate, start and stop a run, and see the primes found. It calls the programs below and changes none of them; its runs are kept in results/panel/. Tested only on an RTX 4070 (12 GB)"],
    ["gpu/gpu_quadratics.py", "Algorithm 3.1 and the forced-prime mode"],
    ["checks/certify.py, checks/bach_bound.py, checks/check_constant.py", "Propositions 4.1 and 4.2; an independent Euler product"],
    ["formulas/families.py, formulas/cubic3d.py, gpu/gpu_families.py", "Appendix F.1"],
    ["formulas/sixd.py, formulas/woven.py, formulas/woven2.py, gpu/gpu_woven.py, checks/certify_woven.py", "Section 5"],
    ["checks/sieve_compare.py, formulas/primetool.py", "Section 6"],
    ["gpu/gpu_factory.py", "Section 7.1"],
    ["gpu/gpu_under.py, gpu/gpu_proven.py, gpu/gpu_big.py, checks/check_big.py", "Sections 7.2, 7.3 and 7.5"],
    ["gpu/gpu_deep.py, gpu/gpu_kara.py", "Section 7.4"],
    ["checks/cpu_race.py", "Section 7.12"],
    ["gpu/gpu_proven_big.py, gpu/tune_proven.py, gpu/gpu_trillion.py", "Sections 7.5 to 7.7"],
    ["gpu/gpu_ntt.py, gpu/gpu_proven_ntt.py", "Section 7.9"],
    ["gpu/gpu_roof_ntt.py", "Section 7.10"],
    ["checks/ecpp_time.py", "Section 7.11"],
    ["gpu/gpu_wheel.py", "Section 7.8"],
    ["formulas/spiral_lab.py", "Sections 8.1 to 8.4 and 8.6"],
    ["formulas/neighbour_lab.py", "Section 8.5"],
    ["gpu/gpu_spiral.py", "Sections 8.6 and 8.8"],
    ["formulas/spiral_proof.py", "Section 8.7"],
    ["formulas/riesel_plane.py, formulas/primewalk.py, formulas/tuples.py, gpu/gpu_mirror.py", "Appendix F.2"],
    ["results/", "One JSON file per run"],
    ["research/", "Notes from the literature searches"],
    ["report/", "The programs that draw the figures and build this document and the plain-language summary"],
  ], [1.8, 2.4], { size: 17 }),
  sec("Appendix F. Side experiments"),
  p("The experiments in this appendix are not among the three main methods. They are recorded because the cyclic families supply the comparison values of Table " + tn("lit") + ", because several of them are negative results, and because the pre-registered tests of Appendix C refer to them."),
  // ---------- 5 ----------
  sub("F.1. Cyclic families of degree 3 to 6"),
  p("If the root field of F is cyclic of prime degree d, then apart from finitely many primes ω(p) is either d or 0, and ω(p) = 0 for a proportion (d − 1)/d of primes, against 1/2 for a quadratic. Such polynomials should therefore dodge long runs of small primes more easily. We tested the one-parameter families of Table " + tn("families") + ". For each family and five parameters, the root counts for all primes below 5,000 were all-or-nothing at 99.5% of primes or more, and the proportion with no root was within 0.01 of (d − 1)/d."),
  ...tbl("families", "The families tested.", ["Family", "Polynomial"], [
    ["Quadratic", "n² + n + A"],
    ["Shanks cubic " + cite("shanks"), "n³ − a n² − (a + 3) n − 1"],
    ["Washington quartic " + cite("wash"), "n⁴ − t² n³ − (t³ + 2t² + 4t + 2) n² − t² n + 1"],
    ["Gras quartic " + cite("gras"), "n⁴ − a n³ − 6n² + a n + 1"],
    ["Lehmer quintic " + cite("lehmer"), "n⁵ + a² n⁴ − (2a³ + 6a² + 10a + 10) n³ + (a⁴ + 5a³ + 11a² + 15a + 5) n² + (a³ + 4a² + 10a + 10) n + 1"],
    ["Gras sextic " + cite("gras"), "n⁶ − 2a n⁵ − (5a + 15) n⁴ − 20n³ + 5a n² + (2a + 6) n + 1"],
  ], [1.2, 3.6]),
  ...tbl("ladder", "Best member of each family among parameters up to 10^{7} (CPU). Measured richness is over n ≤ 30,000.", ["Family", "Measured richness", "Score", "Prime values, n ≤ 30,000", "Digits"], [
    ["Quadratic", "8.30", "8.26", "13,483", "9"],
    ["Shanks cubic", "9.90", "9.76", "8,629", "16"],
    ["Washington quartic", "10.34", "10.49", "4,708", "30"],
    ["Lehmer quintic", "11.48", "11.15", "4,162", "37"],
    ["Gras sextic", "7.73", "7.51", "3,736", "30"],
    ["Gras quartic", "5.36", "5.26", "3,687", "21"],
  ], [1.4, 1, 0.7, 1.2, 0.6]),
  ...figure("ladder", "fig_ladder.png", 520, "Best richness found per family at equal search effort. The row labelled “6D (2D woven with 3D)” is the sextic of Section 5.1. Grey bars are the two families of Remark F.1."),
  rem("Remark F.1 (fixed obstructions)", "The Gras quartic takes the value −4 at n = 1 for every a, so ω(2) ≥ 1 always. The Gras sextic takes the value −27 at n = 1, so ω(3) ≥ 1 always, which costs a factor of 3/2 in (" + en("c") + "). This accounts for the two low rows."),
  thm("Hypothesis F.2", "At equal search effort, the largest richness found in a one-parameter family of cyclic polynomials increases with the degree, provided no small prime has a root for every member of the family."),
  p("This statement (called the Malcolm–Christopher hypothesis in the project notes) is an empirical summary, not a theorem. It held for degrees 2 to 5 in Table " + tn("ladder") + " and for the degree-6 example of Section 5.1."),
  p("The GPU program of Section 3 extends to these families: the dodging tables become root counts of f_{a} modulo p as a function of a modulo p, and the refinement step counts roots modulo a large prime as the degree of gcd(x^{p} − x, f). The complete sweeps of Table " + tn("sweeps") + " gave the following; the values are numerical."),
  ...tbl("sweeps", "GPU sweeps of three families. Richness is the score to 10^{8}.", ["Family", "Parameter range", "Pairings", "Time", "Richness", "By direct count", "Best parameter", "Digits"], [
    ["Shanks", "< 1.3 × 10^{16}", "7.1 × 10^{13}", "245 s", "11.850", "11.73", "7719478819646615", "17 to 25"],
    ["Washington", "< 1.3 × 10^{16}", "7.6 × 10^{12}", "67 s", "12.262", "12.28", "122090569277057", "43 to 52"],
    ["Lehmer", "< 3.0 × 10^{14}", "1.8 × 10^{13}", "179 s", "12.798", "12.41", "288811946178199", "58 to 67"],
  ], [0.9, 1, 0.9, 0.5, 0.7, 0.7, 1.4, 0.7], { size: 16 }),

  // ---------- 9 ----------
  sub("F.2. Further experiments"),
  p("__Higher degrees on the GPU.__ The polynomials of Table " + tn("sweeps") + " were run through the sieve and test of Section 7.1, with roots modulo p from PARI and values computed by Horner's rule in multi-limb arithmetic."),
  ...tbl("poly", "Higher-degree polynomials as sources of primes on the GPU.", ["Polynomial", "Digits", "Primes per second", "Ratio to its CPU version", "Ratio to n² + n + A on the GPU"],
    DATA.poly.map((r) => [r.family.replace(/^\dD /, ""), String(r.digits), fmt(r.gpu), fmt(r.vs_cpu), r.vs_2d.toFixed(2)]), [1.4, 0.6, 1.1, 1.2, 1.5]),
  p("Woven polynomials ran at 0.71, 0.92 and 0.53 of the rate of n² + n + A at equal size (k = 2, 3, 4), in line with Section 6."),
  p("__Rows of the Riesel plane.__ For odd k < 6000 let the weight of k be the number of n in [2000, 6000) for which k·2^{n} − 1 has no prime factor below 2,000. All 531,080 survivors with 300 ≤ n < 1500 were tested, giving 13,724 primes. On a held-back half of the range the rank correlation between weight and primes per row is 0.53, and the top tenth of rows by weight holds 7.5 times the primes of the bottom tenth. But the yield per test is 16.0 primes per 1,000 tests in the top tenth, against 16.2 on average. The pass criterion (15% more per test) failed, as predicted."),
  p("__A walk on the primes.__ Step once per integer and at each prime p turn left if p ≡ 1 (mod 4) and right if p ≡ 3 (mod 4). For the 5,761,454 primes below 10^{8} the largest imbalance between left and right turns is 1,012; for 200 walks with random turns the central 99% of this statistic is 1,208 to 6,884. The walk lies on the side of 3 (mod 4) for 99.96% of its length (Chebyshev's bias). Predicting that the trailing class comes next was correct for 49.996% of 2,760,321 held-back primes."),
  p("__Prime k-tuplets.__ Algorithm 3.1 with forced primes, a second GPU sieve and the GPU test applied to each member in turn finds 2,112 prime sextuplets of 31 digits per second, against 10.4 for a NumPy wheel sieve on 10 processes (our own code; a tuned CPU program would be faster). PARI proved every member prime for 400 of 400 sampled sextuplets. Table " + tn("tuples") + " estimates the time to exceed the current records " + cite("pzk") + " by one digit. No such attempt has been made."),
  ...tbl("tuples", "Estimated waiting times for record k-tuplets with the present, untuned program.", ["k", "Record", "Target", "Candidates per second", "Chance per candidate", "Expected wait"], [
    ["16", "35 digits (2016)", "37 digits", "1.64 × 10^{6}", "9.0 × 10^{−13}", "about 8 days"],
    ["15", "40 digits (2017)", "41 digits", "2.50 × 10^{6}", "1.06 × 10^{−12}", "about 4.4 days"],
    ["14", "50 digits (2013)", "51 digits", "3.96 × 10^{6}", "2.73 × 10^{−13}", "about 11 days"],
  ], [0.4, 1.1, 0.8, 1.2, 1.2, 1]),
  p("__The Lucas–Lehmer–Riesel test.__ For N = k·2^{m} − 1 with k < 2^{m}, the test " + cite("riesel") + " was implemented on the GPU with a sparse Montgomery reduction. It passed all 517 primes among 60,000 candidates at 61, 92 and 292 digits (each proved by PARI) and no composite. Table " + tn("mirror") + " compares its proven primes with probable primes from n² + n + A. It was set aside because it is a classical method; the code is retained."),
  ...tbl("mirror", "Lucas–Lehmer–Riesel on the GPU.", ["Digits", "Proven primes per second", "n² + n + A, probable primes per second", "Ratio"],
    DATA.mirror.map((r) => [String(r.digits), fmt(r.mirror), fmt(r.twod), r.ratio.toFixed(2)]), [0.6, 1.3, 1.8, 0.6]),

  sec("Appendix G. The bound used in Proposition 4.2"),
  p("As read from " + cite("trw") + ", pp. 104–105, and as implemented in `bach_bound.py` and `verify_bach.gp`. Any error of transcription is ours. Here log is the natural logarithm, C_{0} = 1.25506 and λ = 2(2^{3/2} − 1)/3."),
  mono("U(x) = (1/2) [ (2x − 1)² (log(2x − 1) − 1/2) − x² (log x − 1/2) ]", 18),
  mono("c(m) = (2/3) (log m + 5/3)", 18),
  mono("G(x) = x^(3/2)/U(x) · [ 1 + 2^(3/2) + 5λ + 7λ/log x + 4λ/log²x ]", 18),
  mono("       + 12/(x log x) + 8/(x log²x) + 4/(x log³x)", 18),
  mono("       + 12/(x² log x) + 15/(2x² log²x) + 3/(x² log³x)", 18),
  mono("H(x) = 4 C_0 λ x^(3/2)/U(x) + 3 C_0/((log 2) x^(2/3)) + 6/x + (10 + 2 log 2)/(x log x)", 18),
  mono("       + 6/(x log²x) + 2/(x log³x) + 4/(x² log x) + 5/(2x² log²x) + 1/(x² log³x)", 18),
  mono("A(T, m) = c(m) G(T) + H(T)", 18),
  p("Check values from " + cite("trw") + ", Table 1: A(100, 9999999937) = 3.5820, A(1000, 9999999937) = 0.6450, A(5000, 9999999937) = 0.2224, A(1000, 199999999949) = 0.7136."),
];

// ---------- document ----------
const headStyle = (size, before, after) => ({
  run: { font: FONT, size, bold: true, color: INK }, paragraph: { spacing: { before, after }, keepNext: true },
});
const doc = new Document({
  creator: "Malcolm Christopher", title: "Woven polynomials with large Bateman–Horn constants, and GPU generation of primes just below a power of two",
  styles: {
    default: {
      document: { run: { font: FONT, size: 22, color: INK } },
      heading1: headStyle(26, 360, 160),
      heading2: headStyle(22, 240, 110),
    },
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 260 } } } }] },
      { reference: "steps", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "(%1)", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 560, hanging: 420 } } } }] },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18 })] })] }) },
    children: body,
  }],
});
if (eqN !== EORDER.length || tabN !== TORDER.length || figN !== FORDER.length) {
  console.log(`note: ${eqN}/${EORDER.length} equations, ${tabN}/${TORDER.length} tables, ${figN}/${FORDER.length} figures were placed`);
}
Packer.toBuffer(doc).then((buf) => {
  const out = path.join(HERE, "Prime_project_paper.docx");
  fs.writeFileSync(out, buf);
  console.log(`wrote ${out} (${(buf.length / 1e6).toFixed(1)} MB): ${eqN} equations, ${tabN} tables, ${figN} figures, ${REFS.length} references`);
});
