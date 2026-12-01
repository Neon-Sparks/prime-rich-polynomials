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
const { REG, DATA, T, PV, BIG, DEEP, KARA, KFIND, PB, P30, PRATE, TUNE, TGAIN, tuneRow, TR, PSV, trStage, trWorth, trSecs, NTT, nttRate, nttHours, fmt } = require("./build_report.js");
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
const EORDER = ["bh", "c", "cd", "cert", "woven", "wovenL", "roof", "proth"];
const TORDER = ["glance", "engine", "quad", "cert", ...(BACH ? ["bach"] : []), "jw", "woven", "lit", "sieve", "sievespeed",
  "factory", "roof", "sqr", "big", "fft", ...(DEEP ? ["deep"] : []), ...(KARA ? ["kara"] : []), ...(RACE ? ["race"] : []), ...(REPEAT ? ["repeat"] : []),
  "families", "ladder", "sweeps", "poly", "tuples", "mirror", "proth", ...(TUNE && TGAIN ? ["tune"] : []), ...(TR ? ["trillion"] : []), ...(NTT && TR ? ["ntt"] : [])];
const FORDER = ["size", "sievedemo", "sieve", ...(DEEP ? ["sievegain"] : []), "speed", "progress", "ladder",
  ...(TR ? ["deepshare", "deepgain"] : []), ...(NTT && TR ? ["transform", "bigprime"] : [])];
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
  bigprime: "Each bar is the expected running time for one proven prime of 101,108 digits after one more change; shorter is better. These are expectations computed from measured rates. They are not times of actual runs: no prime of this size has been found.",
};
const num = (order, what) => (key) => { const i = order.indexOf(key); if (i < 0) throw new Error(`no ${what} ${key}`); return i + 1; };
const en = num(EORDER, "equation"), tn = num(TORDER, "table"), fn = num(FORDER, "figure");
let eqN = 0, tabN = 0, figN = 0;

const REFS = [
  ["azfg", "S. L. Aletheia-Zomlefer, L. Fukshansky and S. R. Garcia, The Bateman–Horn conjecture: Heuristic, history, and applications, Expo. Math. 38 (2020), 430–479; arXiv:1807.08899. *"],
  ["bach", "E. Bach, Improved approximations for Euler products, in: Number Theory, CMS Conf. Proc. 15, Amer. Math. Soc. (1995), 13–28."],
  ["bh", "P. T. Bateman and R. A. Horn, A heuristic asymptotic formula concerning the distribution of prime numbers, Math. Comp. 16 (1962), 363–367."],
  ["bern", "D. J. Bernstein, Doubly focused enumeration of locally square polynomial values, in: High Primes and Misdemeanours, Fields Inst. Commun. 41 (2004), 69–76."],
  ["cohen", "H. Cohen, High precision computation of Hardy–Littlewood constants, preprint (1998). *"],
  ["dl", "F. Dress and B. Landreau, Polynômes de degré supérieur à 2 prenant beaucoup de valeurs premières, arXiv:1402.7312. *"],
  ["fiori", "A. Fiori, Lower bounds for the least prime in Chebotarev, Algebra Number Theory 13 (2019), 2199–2203; arXiv:1810.09566. *"],
  ["fw", "G. W. Fung and H. C. Williams, Quadratic polynomials which have a high density of prime values, Math. Comp. 55 (1990), 345–353."],
  ["gras", "M.-N. Gras, Table numérique du nombre de classes et des unités des extensions cycliques réelles de degré 4 de Q, Publ. Math. Fac. Sci. Besançon, Théorie des Nombres (1977/78); Special units in real cyclic sextic fields, Math. Comp. 48 (1987), 179–182."],
  ["hl", "G. H. Hardy and J. E. Littlewood, Some problems of ‘Partitio Numerorum’ III: on the expression of a number as a sum of primes, Acta Math. 44 (1923), 1–70."],
  ["hough", "P. Hough, A lower bound for biases amongst products of two primes, Res. Number Theory 3 (2017), Art. 19; arXiv:1610.01943. *"],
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
      "We report computations on two questions: how often a polynomial can take prime values, and how fast primes of 80 to 10,000 digits can be produced on one consumer graphics card. "
      + "(i) For the quadratics n² + n + A we describe a GPU implementation of doubly-focused enumeration. It recovers the published record constants and finds A = 7973353767905339111 with Hardy–Littlewood constant C = 5.4415815, certified through its class number under GRH, and a 69-digit A for which " + (BACH ? "we show, under ERH, that " + erh69 + ", above the largest published value 5.65726388; its class number has not been computed. " : "the numerical value is C = 5.84198, above the published maximum 5.65726388 but not yet certified. ")
      + "(ii) We introduce __woven polynomials__, the minimal polynomials of sums of roots of k quadratics, whose root fields are multiquadratic of degree 2^{k}, together with a covering search for their constants. We give explicit polynomials of degree 4, 8 and 16 with Bateman–Horn constants 12.27, 14.15 and 15.77, confirmed through the class numbers of the 2^{k} − 1 quadratic subfields. We found no comparable values in the literature for degree 3 or more. "
      + "(iii) We verify experimentally that, once a sieve is applied, such polynomials give no more primes per primality test than consecutive integers do, as Mertens' theorem predicts. "
      + "(iv) Candidates N = 2^{b} − (n² + n + A) admit a very cheap modular reduction. "
      + (DEEP ? `With a sieve to 10^{9}, our GPU implementation produces ${(DEEP.rows[0].deep_primes_per_second / 1e6).toFixed(1)} × 10^{6} probable primes per second at 78 digits, ${(DEEP.rows[2].deep_primes_per_second / 1e4).toFixed(1)} × 10^{4} at 309 digits and about ${fmt(DEEP.rows[3].deep_primes_per_second)} at 1,002 digits. `
        : "Our GPU implementation produces 7.9 × 10^{6} probable primes per second at 78 digits and 3.5 × 10^{4} at 309 digits. ")
      + (RACE ? `On the same candidates the GPU test is ${Math.round(RACE.rows[1].ratio)} times faster at 309 digits than GMP on twelve processor threads, and ${Math.round(RACE.rows[3].ratio)} times at 5,010 digits. ` : "")
      + (PV ? `A variant covered by Proth's theorem yields proven primes at ${pvRange} of that rate` + (PB ? `, and proven primes of ${P30 ? fmt(P30.digits) + " and " : ""}10,019 digits` : "") + ". " : "")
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
    "**A GPU search for quadratics** (Sections 3 and 4). An implementation of doubly-focused enumeration " + cite("bern", "sor") + " examines 10^{17} values of A per second. It finds n² + n + 7973353767905339111 with C = 5.4415815 (certified), which exceeds the published values for discriminants of up to 30 digits, and a 69-digit A with " + (BACH ? erh69 + " under ERH, above the largest published value." : "C = 5.84198 (numerical only).") + "",
    "**Cyclic families of degree 3 to 6** (Appendix F.1). At equal search effort the best constant found increases with the degree, provided the family has no fixed small prime at which every member has a root.",
    "**Woven polynomials** (Section 5). A construction from k quadratics that yields Galois polynomials of degree 2^{k}, a covering search for its constants, and a formula for C(F) through quadratic class numbers. Explicit examples reach C(F) = 15.77 at degree 16.",
    "**Sieving and richness are one resource** (Section 6). Sieved to 10^{5}, every candidate source we tried has prime density between 19.2 and 21.3 times that of random integers; Mertens' theorem gives 20.5.",
    "**Primality testing on a GPU** (Section 7). A Montgomery-form Fermat test in CUDA; the __roof formula__ N = 2^{b} − (n² + n + A), whose reduction costs two word multiplications per limb; a Proth-type variant whose primes are proven; a sieve to 10^{9} on the GPU; and measurements up to 10,019 digits with Karatsuba squaring and a first FFT squaring.",
    ...(NTT && TR ? ["**Proven primes at large sizes** (Appendix F.3). The Proth-type variant with settings tuned by measurement, a GPU sieve continued from 10^{9} to 10^{13}, and an exact squaring by a number-theoretic transform. It gives proven primes of 10,019 and 30,209 digits, and at 101,108 digits a measured rate that corresponds to one proven prime in about " + nttHours(1e13).hours.toFixed(1) + " hours. No run at that size has been made."] : []),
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
  sub("1.3. What is and is not claimed"),
  ...bullets([
    "The algebra behind woven polynomials is elementary. Two literature searches found no earlier use of the construction to obtain large Bateman–Horn constants, and no published constant above 7.2 for degree 3 or more. This is not proof of novelty: the searches were limited (Section 5.5).",
    "All class numbers were computed with PARI's `quadclassunit` " + cite("pari") + ", whose output is correct under GRH. Published records are conditional in the same way.",
    "Values described as __numerical__ are truncated Euler products, cross-checked by counting primes. They are not certified.",
    "For the 69-digit quadratic we prove an interval under ERH (Proposition 4.2), not an exact value.",
    "Primes from the speed experiments are probable primes (one Fermat test), except where a proof is stated.",
    "Speed ratios against a CPU use one core of Python as the baseline unless stated. Section 7.5 gives a measured comparison with GMP on all processor threads.",
    "Comparing constants across degrees is of limited meaning: the count of prime values is governed by C(F)/deg F (Remark 5.6).",
  ]),
  sub("1.4. Method of work and plan of the paper"),
  p("Before each experiment a pass criterion and a prediction were written into the project file `TESTS.md`, and results were added without altering the criteria. Scores were fitted on small primes only and then compared with counts of actual prime values. Final constants were recomputed by independent code. Of " + REG.length + " tests with a pass criterion, " + nPass + " passed and " + nFail + " failed; Appendix C lists them all. The programs, data and commands needed to repeat each result are described in Appendices D and E."),
  p("The three main methods are treated in Sections 3 and 4 (quadratics), 5 (woven polynomials) and 7 (the roof formula and primality testing), with the role of the sieve in Section 6. Side experiments are collected in Appendix F; its last part, F.3, contains the proven primes, the sieve to 10^{13} and the transform squaring. Section 9 lists the claims that most need independent checking, and how to check them."),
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
  p("Two independent searches of the literature (about 25 queries, with the papers that could be obtained read in full or in part) found no use of composita of quadratic fields to produce polynomials with large Bateman–Horn constants. The closest work found is listed in Table " + tn("lit") + ". A partial search of MathOverflow (questions tagged prime-numbers together with polynomials, algebraic-number-theory or computational-number-theory, filtered by title, with six threads read) found no larger constants and no description of this construction; the largest values mentioned there are a cubic of richness about 6.9 and unspecified quadratics “higher than 9”. Several monographs and math.stackexchange were not searched, so the construction may well be known."),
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
  plain("To decide whether a large number N is prime, the program computes the power 2^{N−1} and looks at the remainder on division by N. A theorem of Fermat says that if N is prime the remainder is always 1. So a remainder other than 1 proves that N is composite, and a remainder of 1 makes N a “probable prime”: composite numbers that pass are extremely rare at these sizes, but the test alone is not a proof. The power is reached by squaring over and over, about 3.3 squarings for each decimal digit of N, and after each squaring only the remainder is kept. Nearly all the running time of every program in this section goes into those squarings."),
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
  rem("Remark 7.1 (the baseline)", "The CPU column is one core of interpreted Python with the same test and a tuned sieve. The same test in PARI on one core is 4.5, 5.9 and 3.8 times faster than Python at 31, 100 and 300 digits. A well-written program on all 12 threads would thus be about 30 to 50 times our baseline, leaving the GPU ahead by a factor of roughly 45 to 80. This is an estimate from two measurements; Section 7.5 gives a direct comparison."),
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
  plain("Two things change when the numbers pass about a thousand digits. A whole test takes too long for one uninterrupted run on the graphics card, so it is cut into slices of a few dozen squarings each. And the school method of squaring, which multiplies every digit by every digit and so takes four times as long when the number is twice as long, becomes the bottleneck. This section records a first attempt at a faster method, the FFT with decimal arithmetic. It gave correct answers but was slower. The two methods that worked are in Section 7.4 and Appendix F.3."),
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
  sub("7.5. A CPU baseline, and repeatability"),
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


  // ---------- 10 ----------
  sec("8. Limitations and open questions"),
  ...bullets([
    "For A_{69} only an interval valid under ERH is known (Proposition 4.2). Its class number has not been computed; the computation had run for more than eight hours without finishing and may be out of reach of general-purpose software. Proposition 4.2 is quoted from " + cite("trw") + ", where its proof is only sketched, and our use of it has not been checked independently.",
    "The constants for the cubic, quartic and quintic families are numerical. Certifying them requires class numbers of cyclic fields of degree 3 to 5.",
    "All certified values assume GRH.",
    "The woven construction has not been reviewed by a specialist, and its novelty has been checked only by limited searches. For the roof formula a brief search (about ten queries) found every ingredient well documented, namely primes 2^{q} − c with small c in cryptography " + cite("solinas") + " and batch probable-prime testing on GPUs, but no use of a polynomial offset chosen to avoid small primes and no use of the fold reduction in GPU batch testing. That search was shallow.",
    "The sieve of Section 7.4 stops at 10^{9} because its primes are held as 32-bit numbers. Only the large Proth-type program continues beyond that, to 10^{13} (Appendix F.3). The programs for n² + n + A and for the woven polynomials still use the old sieve.",
    "Below about 1,000 digits the Proth-type variant is slower than the roof formula and has not been tuned; the tuning of Appendix F.3 concerns the large sizes only. At those sizes the reduction after each squaring has not been tuned, the size at which transform squaring overtakes Karatsuba squaring has not been located, and the transform squaring has not been built into the roof formula itself.",
    "The speed comparisons are with our own earlier programs and with GMP. No comparison has been made with the specialised programs used in distributed prime searches, which have had many years of optimisation; we do not claim to be faster than they are (Section 7.5).",
    (PB ? "The proven primes of 10,019 digits" + (P30 ? " and " + fmt(P30.digits) + " digits" : "") + " are of the special Proth shape of Appendix F.3. The largest outputs of the roof formula itself are probable primes only." : "The largest outputs (10,019 digits) are probable primes only."),
    "The runtime compiler fails on one kernel source at exactly 11 limbs; the program uses 12 limbs there, at some cost near 100 digits.",
    "Open: how large can the least completely split prime of a multiquadratic field of degree 2^{k} be made, as a function of its discriminant, by a covering search of this kind, and how does the result compare with the bounds of " + cite("fiori") + "?",
    "Open: a source of candidates that is both rich before sieving and cheap to test. By Section 6 this would not raise the yield per test; it would only shorten the sieve.",
  ]),

  sec("9. A request for independent checking"),
  p("This work was done outside any institution and has not been refereed. The author would be grateful to any reader who checks a part of it. The claims that most need checking are listed below in order of importance, with what is needed to check each one and the outcome that would confirm or refute it. The programs and all result files are public at https://github.com/Neon-Sparks/prime-rich-polynomials, and corrections can be reported through the issue tracker there."),
  ...steps([
    "**The interval for A_{69} (Proposition 4.2).** (a) Is the bound of " + cite("trw") + " quoted correctly, and does it apply as stated to the Kronecker symbol modulo |D| = 4A_{69} − 1, a 70-digit modulus that need not be prime? In " + cite("trw") + " the modulus is a prime, and the proof is given only in outline, with reference to " + cite("bach") + ". The functions G and H exactly as we used them are written out in Appendix G. (b) Recompute the interval. The file `verify_bach.gp`, about forty lines of PARI/GP that share nothing with our GPU program, does this from the primes below 2 × 10^{7} in about a minute and gives 5.7587 < C(D) < 5.9271; the GPU program with T = 5 × 10^{8} gives " + (b69 ? b69.C_low.toFixed(5) + " < C(D) < " + b69.C_high.toFixed(5) : "a narrower interval") + ". (c) Compute the class number of D = 1 − 4A_{69} (A_{69} is in Appendix A). Proposition 4.1 then gives C(D) exactly, and a value outside our interval would show that we have made a mistake.",
    "**Is a larger constant known?** We compared with " + cite("jw") + " and found nothing later, but our searches were limited. A reference to any polynomial n² + n + A with a larger established C(D) would settle the matter.",
    "**Woven polynomials (Section 5).** Is the construction already known as a source of large Bateman–Horn constants? The values can be rechecked from Appendix B, which lists the discriminant, class number and regulator of every quadratic subfield; formula (" + en("wovenL") + ") needs in addition only the root counts of F modulo primes below 10^{6}.",
    "**The roof formula (Section 7.2).** Has a polynomial offset below a power of two, chosen to avoid small prime factors, been used before to produce primes?",
    "**The primes.** The fifty 1,002-digit numbers of Section 7.2 were proved prime with PARI, but no certificates were kept. The 10,019-digit numbers 2^{33280} − c of Appendix A are probable primes only; a proof for one of them would be welcome. The numbers of Appendix F.3 are proven by Proth's theorem, and each proof can be repeated with one modular exponentiation. All lists are in the result files.",
  ]),
  p("A negative report is as useful as a positive one. If any of the points above turns out to be wrong, the corresponding claim will be withdrawn in the next version of this report."),

  sec("References"),
  p("Items marked * were consulted during the project, in full or in the part cited. Bibliographic details were checked against publisher and arXiv records on 1 December 2026, with three exceptions: Cohen's preprint, the volume and page of Proth's note, and the Karatsuba–Ofman translation could not be confirmed from a primary source.", { run: { size: 19 } }),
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
  p("Run each command from the project folder. Every program checks its own criterion and prints PASS or FAIL; results are written to the `results` folder. Searches that are stopped by the clock, or that use a random seed, need not return the same polynomial twice; the polynomials reported here are stored in the result files and can be re-scored exactly."),
  ...plainTable(["Result", "Command", "Output in results/"], [
    ["Section 3, checks", "python gpu_quadratics.py selftest", ""],
    ["Table " + tn("engine") + ", sweeps", "python gpu_quadratics.py run 47 ; python gpu_quadratics.py run 53", "gpu_level47.json, gpu_level53.json"],
    ["Table " + tn("engine") + ", forced primes", "python gpu_quadratics.py forced 131 10 ; python gpu_quadratics.py forced 401 10", "gpu_forced131_seed0.json, gpu_forced401_seed0.json"],
    ["Table " + tn("cert"), "python certify.py 41 132874279528931 3399714628553118047 7973353767905339111", ""],
    ...(BACH ? [["Table " + tn("bach"), "python bach_bound.py", "bach_bound.json"], ["Independent check of Table " + tn("bach") + " (PARI/GP only)", "gp -q verify_bach.gp", ""]] : []),
    ["Independent check of the A_{69} product", "python check_constant.py 103475563514804804043134778389755166858052043658154740914966895410781", ""],
    ["Independent check of any C(D)", "python check_constant.py A [LIMIT]", ""],
    ["Table " + tn("ladder"), "python families.py ; python cubic3d.py", "families_summary.json, cubic3d_summary.json"],
    ["Table " + tn("sweeps"), "python gpu_families.py selftest ; python gpu_families.py run 3 ; run 4 ; run 5", "gpu_family3.json, gpu_family4.json, gpu_family5.json"],
    ["Section 5.1", "python sixd.py", "sixd_summary.json"],
    ["Table " + tn("woven") + ", CPU rows", "python woven.py ; python woven2.py", "woven_summary.json, woven_pursuit.json"],
    ["Table " + tn("woven") + ", GPU rows", "python gpu_woven.py 2 ; python gpu_woven.py 3 ; python gpu_woven.py 3 1e15 ; python gpu_woven.py 4", "gpu_woven2.json, gpu_woven3.json, gpu_woven4.json"],
    ["Table " + tn("woven") + ", class-number values; Appendix B", "python certify_woven.py", "certify_woven.json"],
    ["Tables " + tn("glance") + ", " + tn("sieve") + ", " + tn("sievespeed"), "python sieve_compare.py", "sieve_compare.json"],
    ["Section 6, CPU benchmark", "python primetool.py bench", "benchmark.json"],
    ["Table " + tn("factory"), "python gpu_factory.py selftest ; python gpu_factory.py bench", "gpu_factory.json"],
    ["Table " + tn("roof"), "python gpu_under.py selftest ; python gpu_under.py bench", "gpu_under.json"],
    ["Table " + tn("sqr") + "; 1,002 digits", "python gpu_under.py titanic 20", "gpu_under_titanic.json"],
    ["Table " + tn("proth"), "python gpu_proven.py selftest ; python gpu_proven.py bench", "gpu_proven.json"],
    ["Tables " + tn("big") + ", " + tn("fft"), "python gpu_big.py bench ; python check_big.py", "gpu_big.json, check_big.json"],
    ...(DEEP ? [["Table " + tn("deep"), "python gpu_deep.py selftest ; python gpu_deep.py bench", "gpu_deep.json"]] : []),
    ...(KARA ? [["Table " + tn("kara") + "; Section 7.4", "python gpu_kara.py tune ; python gpu_kara.py bench ; python gpu_kara.py find 1040 5", "gpu_kara.json, gpu_kara_find1040.json"]] : []),
    ...(RACE ? [["Tables " + tn("race") + ", " + tn("repeat"), "python cpu_race.py race ; python cpu_race.py repeat", "cpu_race.json, repeat_timings.json"]] : []),
    ["Table " + tn("poly"), "python gpu_factory.py selftest-poly ; python gpu_factory.py bench-poly ; python gpu_factory.py bench-woven", "gpu_factory_poly.json, gpu_factory_woven.json"],
    ["Appendix F.2, Riesel plane", "python riesel_plane.py", "riesel_summary.json"],
    ["Appendix F.2, walk", "python primewalk.py", "primewalk_summary.json"],
    ["Table " + tn("tuples"), "python tuples.py selftest ; python tuples.py race ; python tuples.py estimate K DIGITS", "tuples_race.json"],
    ["Table " + tn("mirror"), "python gpu_mirror.py selftest ; python gpu_mirror.py bench", "gpu_mirror.json"],
    ...(PB ? [["Appendix F.3, large sizes", "python gpu_proven_big.py selftest ; python gpu_proven_big.py hunt 1040 ; python gpu_proven_big.py hunt 3136 1 120 4096 ; python gpu_proven_big.py rate 10496 8192 120", "gpu_proven_big1040.json, gpu_proven_big3136.json, gpu_proven_big_rate.json"]] : []),
    ...(TUNE && TGAIN ? [["Table " + tn("tune"), "python tune_proven.py one NL BATCH KBASE LOCALN TPB SECONDS", "tune_proven.json"]] : []),
    ...(TR ? [["Table " + tn("trillion"), "python gpu_trillion.py selftest ; python gpu_trillion.py run 1e13 ; python gpu_trillion.py hunt 1040", "gpu_trillion_1e13.json, gpu_proven_big1040_sieved.json"]] : []),
    ...(NTT && TR ? [["Table " + tn("ntt"), "python gpu_ntt.py selftest ; python gpu_ntt.py bench ; python gpu_proven_ntt.py selftest ; python gpu_proven_ntt.py rate 10496 8192 90", "gpu_ntt.json, gpu_proven_ntt_rate.json"]] : []),
    ["Figures and this document", "cd report ; python make_figures.py ; node build_paper.js", "report/"],
  ], [1.3, 2.3, 1.2], { size: 16, mono: [1] }),

  sec("Appendix E. Files"),
  ...plainTable(["File", "Contents"], [
    ["TESTS.md", "Every test: criterion, prediction, result, and corrections made along the way"],
    ["gpu_quadratics.py", "Algorithm 3.1 and the forced-prime mode"],
    ["certify.py, bach_bound.py, check_constant.py", "Propositions 4.1 and 4.2; an independent Euler product"],
    ["families.py, cubic3d.py, gpu_families.py", "Appendix F.1"],
    ["sixd.py, woven.py, woven2.py, gpu_woven.py, certify_woven.py", "Section 5"],
    ["sieve_compare.py, primetool.py", "Section 6"],
    ["gpu_factory.py", "Section 7.1"],
    ["gpu_under.py, gpu_proven.py, gpu_big.py, check_big.py", "Sections 7.2 to 7.3"],
    ["gpu_deep.py, gpu_kara.py", "Section 7.4"],
    ["cpu_race.py", "Section 7.5"],
    ["gpu_proven_big.py, tune_proven.py, gpu_trillion.py", "Appendix F.3, large sizes and the sieve to 10^{13}"],
    ["gpu_ntt.py, gpu_proven_ntt.py", "Appendix F.3, transform squaring"],
    ["riesel_plane.py, primewalk.py, tuples.py, gpu_mirror.py", "Appendix F.2"],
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

  sub("F.3. A variant of the roof formula with proven primes"),
  plain("The primes of the roof formula are probable primes. A small change of shape makes them provable at no extra cost. The numbers N = 2^{b} − n·2^{a} + 1 have the property that N − 1 is divisible by a very high power of two, and for such numbers a theorem of Proth (1878) applies: compute the remainder of 3^{(N−1)/2} on division by N. If it is N − 1 then N is prime, with certainty; if it is anything else N is composite. The calculation is as long as the ordinary test, and anyone can repeat it on an ordinary processor."),
  ...(PV ? [
    eq("proth", [mr("N(m) = "), msup("2", "b"), mr(" − 3m · "), msup("2", "a"), mr(" + 1,      b = 32·L,   a = 32·⌈L/2⌉,   1 ≤ 3m < "), msup("2", "63"), mr(".")]),
    thm("Proposition F.3", "Let N be as in (" + en("proth") + "). Then N is prime if and only if 3^{(N−1)/2} ≡ −1 (mod N)."),
    proof("Write N − 1 = 2^{a} k with k = 2^{b−a} − 3m, so that 0 < k < 2^{a}. Suppose the congruence holds and let q be a prime factor of N. The order of 3 modulo q divides N − 1 but not (N − 1)/2, hence is divisible by 2^{a}, and so q ≡ 1 (mod 2^{a}). Thus q > 2^{a} > √N, and N is prime; this is Proth's theorem " + cite("proth") + ". Conversely, b and a are even, so N ≡ 2 (mod 3) and N ≡ 1 (mod 4); by quadratic reciprocity (3 | N) = (N | 3) = −1, and Euler's criterion gives the congruence when N is prime."),
    worked("With b = 8 and a = 4 the candidates are N = 257 − 16n with n a multiple of 3. For n = 9 we get N = 113, with N − 1 = 7·2⁴, and 3^{56} leaves the remainder 112 = N − 1 on division by 113; so 113 is prime. For n = 3 we get N = 209, and 3^{104} leaves the remainder 4, not 208; so 209 is composite (it is 11 × 19). The 30,209-digit prime of this section is the same calculation with b = 100,352, a = 50,176 and n = 126,231."),
    p("The test has the same length as a Fermat test, and here 2^{b} ≡ 3m·2^{a} − 1 (mod N), so that an overflow v above 2^{b} is folded by adding 3mv at limb ⌈L/2⌉ and subtracting v at limb 0. Verdicts agreed with Python on 20,000 of 20,000 candidates at 78, 116 and 309 digits, and on 5,000 more at each size with 3m near 2^{61}. PARI's `isprime` confirmed 300 of 300 sampled outputs at each size of Table " + tn("proth") + "."),
    ...tbl("proth", "Proven primes from (" + en("proth") + ") against probable primes from the roof formula.", ["Digits", "Proven primes per second", "Roof, probable primes per second", "Ratio", "Tests per second, proven and roof"],
      PV.map((x) => [String(x.digits), fmt(x.proven_primes_per_second), fmt(x.roof_primes_per_second), x.ratio.toFixed(2),
        `${(x.proven_tests_per_second / 1e6).toFixed(2)} × 10^{6} and ${(x.roof_tests_per_second / 1e6).toFixed(2)} × 10^{6}`]), [0.6, 1.3, 1.5, 0.6, 1.8]),
    p("The criterion fixed in advance was a ratio of at least 0.8 at every size; it failed. Part of the gap is implementation: at the two smaller sizes the roof formula uses a product-then-fold squaring that this variant lacks, and at 184 digits the variant ran more tests per second but its tuning run chose a shallower sieve. No further tuning was done. The rate is comparable to that of the Lucas–Lehmer–Riesel program of Appendix F.2."),
  ...(PB ? [
      p("__Large sizes.__ The program was later given the slicing of Section 7.3 and the sieve and Karatsuba squaring of Section 7.4 (`gpu_proven_big.py`). For this modulus the half of the square above 2^{b} is folded back in three passes, each of the form acc ← acc + (h·n)·2^{a} − h. At 10,019 digits (b = 33280, a = 16640) it ran " + PB.tests_per_second.toFixed(1) + " tests per second on a batch of " + fmt(PB.tested) + " candidates sieved to 10^{9}, as fast as the roof formula at that size (Table " + tn("kara") + "), and found " + PB.proven + " primes in " + fmt(PB.seconds) + " seconds: N = 2^{33280} − n·2^{16640} + 1 for n = " + PB.primes.map((x) => x.n).join(", ") + "."),
      p("These are proven primes, and the proof does not depend on the GPU program. For each N we checked that N = k·2^{a} + 1 with 0 < k < 2^{a}, and recomputed 3^{(N−1)/2} ≡ −1 (mod N) on the CPU with GMP and again with PARI; by Proposition F.3 that is a proof. As a further check, PARI's general routine `isprime`, which uses a different criterion, also reports each of them prime."),
      ...(P30 ? [p("With all working storage moved from per-thread memory to ordinary GPU memory (private memory is kept only for pieces of at most 1,312 limbs) and with checkpoints, the same program found a proven prime of " + fmt(P30.digits) + " digits, " + P30.primes.filter((x) => x.proven)[0].form.replace(/\^(\d+)/g, "^{$1}") + ", after " + fmt(P30.tested) + " tests in " + fmt(P30.seconds / 60) + " minutes (" + P30.tests_per_second.toFixed(2) + " tests per second)" + (P30.proven > 1 ? "; the same batch contained a second, with n = " + P30.primes.filter((x) => x.proven)[1].n : "") + ". " + (P30.proven > 1 ? "Both were" : "It was") + " confirmed in the same way with GMP and PARI" + (P30.proven_by_pari_isprime === P30.proven ? ", and by PARI's `isprime`" : "") + ".")] : []),
      ...(TUNE && TGAIN ? (() => {
        const order = [[3136, 4096, 130, 1312], [3136, 4096, 196, 1568], [3136, 8192, 196, 1568], [3136, 16384, 196, 1568],
          [10496, 2048, 164, 1312], [10496, 4096, 130, 1312], [10496, 4096, 164, 1312], [10496, 4096, 328, 1312], [10496, 8192, 164, 1312], [10496, 12288, 164, 1312], [10496, 16384, 164, 1312]];
        const piece = (nl, t) => { let x = nl; while (x > t && x % 2 === 0) x /= 2; return x; };
        const rows = order.map((o) => [o, tuneRow(...o)]).filter((x) => x[1]);
        const k1 = tuneRow(10496, 4096, 130, 1312), k2 = tuneRow(10496, 4096, 164, 1312), b2 = tuneRow(10496, 8192, 164, 1312);
        return [
          plain("Before anything else was changed, the program's settings were measured one at a time and the best of each was kept. The method stayed the same.", "tuning"),
          p("__Tuning.__ Four parameters of this program were then measured: the number of candidates tested at once, the size at which the Karatsuba recursion stops, the largest piece squared in per-thread memory, and the number of threads per block. Each setting was timed for 90 seconds in a process of its own; timings taken one after another in a single process disagreed by up to a factor of two at 101,108 digits, a setting that needs much per-thread memory slowing those measured after it. Table " + tn("tune") + " gives the rates." + (k1 && k2 && b2 ? " The batch size matters most: at 101,108 digits 8,192 candidates run " + (b2.tests_per_second / k2.tests_per_second).toFixed(2) + " times as many tests per second as 4,096, and 12,288 or 16,384 fewer again. Stopping the recursion at 164 limbs instead of 82 gave a further factor of " + (k2.tests_per_second / k1.tests_per_second).toFixed(2) + ". Threads per block made no measurable difference between 64 and 128, and 256 was slower." : "") + " With the settings adopted (8,192 candidates from 2,000 limbs up, recursion to at most 200 limbs, per-thread memory for at most 1,600 limbs) the rate at 101,108 digits rose from " + TGAIN.before.tests_per_second.toFixed(4) + " to " + TGAIN.after.tests_per_second.toFixed(4) + " tests per second, a factor of " + TGAIN.times.toFixed(2) + "; the program still agrees with PARI on 2,000 candidates and finds the same four primes at 10,019 digits."),
          ...tbl("tune", "Tuning of `gpu_proven_big.py`, 128 threads per block. The two piece sizes are those actually reached by halving the number of limbs.", ["Digits", "Candidates at once", "Recursion stops at (limbs)", "Per-thread memory up to (limbs)", "Tests per second", "Expected hours per prime"],
            rows.map(([o, r]) => [fmt(Math.floor(o[0] * 32 * Math.log10(2)) + 1), fmt(o[1]), String(piece(o[0], o[2])), fmt(piece(o[0], o[3])), r.tests_per_second.toFixed(4), r.expected_hours_per_prime.toFixed(1)]), [0.8, 1.0, 1.1, 1.2, 0.9, 1.0]),
        ];
      })() : []),
      ...(PRATE ? [p("At " + fmt(PRATE.digits) + " digits the measured rate is " + PRATE.tests_per_second.toFixed(3) + " tests per second (" + fmt(PRATE.batch) + " candidates at once), which with one prime in about " + fmt(1 / PRATE.chance_per_candidate) + " candidates gives an expected " + fmt(PRATE.expected_hours_per_prime) + " hours per prime" + (TR ? " (less with the deeper sieve described next)" : "") + ". No such run has been made.")] : []),
      ...(TR ? (() => {
        const w = TR.worth["10496"], last = TR.stages[TR.stages.length - 1];
        const gain = (nl, to) => trWorth(nl, to).gain_one_batch.toFixed(2);
        return [
          plain("The sieve of Section 7.4 stops at a billion because it keeps its primes in memory. This one carries on to ten trillion, in two parts. A prime maker produces every prime in a slice of 134 million numbers, uses them and discards them. A striker then works out, for each prime p, the one position in every p consecutive candidates at which p divides the candidate, and strikes that candidate out. Each candidate removed saves a whole primality test.", "the deeper sieve"),
          p("__Sieving to 10^{13}.__ The sieve of Section 7.4 stops at 10^{9} because its primes are stored. A second program (`gpu_trillion.py`) continues from there without storing them. The odd numbers of each interval of length 2^{27} are sieved on the GPU by the primes below √y and the survivors compacted; for each prime p so obtained, the residue m ≡ (2^{b−a} + 2^{−a})/3 (mod p) at which p divides N(m) is computed in Montgomery form with 64-bit words, at a cost of about 2 log_{2} a modular squarings, since multiplication and division by 2 are additions. A candidate at that residue is struck out and p is recorded against it."),
          p("Three checks were fixed in advance. The numbers of primes produced in (10^{9}, 10^{k}] equal π(10^{k}) − π(10^{9}) for k = 10, 11, 12, 13 (" + fmt(last.primes_so_far) + " for k = 13). For 60,000 survivors of the sieve to 10^{9} at each of 10,019, 30,209 and 101,108 digits, every strike (" + fmt(TR.sizes["1040"].struck) + ", " + fmt(TR.sizes["3136"].struck) + " and " + fmt(TR.sizes["10496"].struck) + " of them) was confirmed by reducing N modulo the recorded prime with GMP. The six primes found earlier survive. Table " + tn("trillion") + " gives the share of candidates removed, which follows the prediction 1 − ln 10^{9}/ln y of Mertens' theorem (Figure " + fn("deepshare") + "), and the cost. Almost all of the time is spent sieving for the primes: the residues for all " + (last.primes_so_far / 1e11).toFixed(2) + " × 10^{11} primes take " + fmt(last.sizes["10496"].seconds_residues) + " seconds."),
          ...tbl("trillion", "Sieving the candidates of `gpu_proven_big.py` beyond 10^{9}. Seconds are for one number size. The last three columns give the expected time per prime relative to the sieve to 10^{9}, counting the time of the deeper sieve and charging all of it to one batch (4,096 candidates at 10,019 digits, 8,192 at the other sizes); values below 1 mean the sieve costs more than it saves.",
            ["Sieved to y", "Primes used", "Seconds", "Removed at 101,108 digits", "1 − ln 10^{9}/ln y", "Gain at 10,019 digits", "Gain at 30,209", "Gain at 101,108"],
            TR.stages.map((s) => ["10^{" + (String(s.to).length - 1) + "}", fmt(s.primes_so_far), fmt(trSecs(s.to)), (100 * s.sizes["10496"].share).toFixed(2) + "%", (100 * s.sizes["10496"].predicted_share).toFixed(2) + "%", gain("1040", s.to), gain("3136", s.to), gain("10496", s.to)]),
            [0.6, 1.2, 0.6, 0.9, 0.9, 0.7, 0.7, 0.7]),
          ...figure("deepshare", "fig_deepshare.png", 500, "Share of the candidates removed by sieving from 10^{9} to y: measured on " + fmt(3 * TR.candidates) + " candidates (the three sizes together), and the prediction 1 − ln 10^{9}/ln y. Below each depth is the time taken for one number size."),
          worked("__Where a prime strikes.__ With b = 8 and a = 4 the candidates are N(m) = 257 − 48m. For p = 7 the rule gives m ≡ (2⁴ + 2^{−4})/3 (mod 7). Modulo 7, 2⁴ = 16 leaves 2, the inverse of 2 is 4, their sum is 6, and 6/3 = 2. So 7 divides N(m) whenever m leaves remainder 2 on division by 7; indeed N(2) = 161 = 7 × 23. __How much a deeper sieve removes.__ Going from 10^{9} to 10^{13} leaves the fraction ln 10^{9}/ln 10^{13} = 9/13 of the candidates, so it removes 4/13 = 30.8%; the measured share at 101,108 digits is " + (100 * trStage(1e13).sizes["10496"].share).toFixed(1) + "%. __Whether it pays.__ The last step, from 10^{12} to 10^{13}, takes " + ((trSecs(1e13) - trSecs(1e12)) / 60).toFixed(0) + " minutes and removes 1 − 12/13 = 7.7% of what is left. At 101,108 digits a batch of 8,192 tests took " + (8192 / w.tests_per_second / 3600).toFixed(1) + " hours with Karatsuba squaring, and 7.7% of that is " + (0.0769 * 8192 / w.tests_per_second / 3600).toFixed(1) + " hours, so the step pays. At 10,019 digits a batch of 4,096 takes " + (4096 / TR.worth["1040"].tests_per_second / 60).toFixed(0) + " minutes, and 7.7% of that is " + (0.0769 * 4096 / TR.worth["1040"].tests_per_second).toFixed(0) + " seconds, so it does not."),
          p("With the sieve to 10^{13} the expected time per prime at 101,108 digits falls from " + w.hours_per_prime_before.toFixed(1) + " to " + trWorth("10496", 1e13).hours_per_prime_one_batch.toFixed(1) + " hours. The depth beyond which further sieving costs more than it saves is about 10^{10} at 10,019 digits, 10^{12} at 30,209 digits and 10^{13} at 101,108 digits on this GPU (Figure " + fn("deepgain") + "); it moves up if several batches share one sieve, whose cost does not depend on the number of candidates."
            + (PSV ? " As an end-to-end check, a batch of " + fmt(PSV.tested) + " candidates of 10,019 digits from the list sieved to 10^{13} contained " + PSV.proven + " primes (9.5 expected), each confirmed with GMP and PARI as above: N = 2^{33280} − n·2^{16640} + 1 for n = " + PSV.primes.map((x) => x.n).join(", ") + ". The first four are those found before." : "")),
          ...figure("deepgain", "fig_deepgain.png", 500, "The last three columns of Table " + tn("trillion") + ": expected primes per hour relative to the sieve to 10^{9}, with the time of the deeper sieve charged to one batch."),
        ];
      })() : []),
      ...(NTT && TR ? (() => {
        const b = NTT.best, big = nttRate(10496), mid = nttRate(3136), old = TGAIN ? TGAIN.after.tests_per_second : 0.0747, h = nttHours(1e13);
        const small = nttRate(1040, 4096), oldSmall = DATA.proven_rate.rows.filter((r) => r.limbs === 1040).slice(-1)[0];
        const shape = { 1040: [12, 17], 3136: [13, 25], 10496: [15, 21] }, dg = { 1040: "10,019", 3136: "30,209", 10496: "101,108" };
        return [
          plain("School squaring multiplies every digit by every digit. The transform method avoids that. The digits of the number are treated as a list. A transform turns the list into another list of the same length, in which squaring the number becomes simply squaring each entry on its own. The inverse transform and a round of carrying then give the digits of the square. The work grows only a little faster than the length of the number. The earlier attempt (Section 7.3) used decimal fractions, which need rounding and safety checks. This one does all its arithmetic with whole-number remainders modulo one special prime, so the result is exact.", "transform squaring"),
          p("__Transform squaring.__ The floating-point FFT of Section 7.3 was slower than schoolbook squaring. A second attempt (`gpu_ntt.py`) uses instead a number-theoretic transform modulo the prime p = 2^{64} − 2^{32} + 1, for which 2^{64} ≡ 2^{32} − 1 and 2^{96} ≡ −1, so that a product of two residues is reduced with shifts, additions and subtractions alone. The number is cut into digits of w bits, with w and the length 2^{L} chosen so that twice the number of digits is at most 2^{L} and every coefficient of the square is below 2^{62}; the square is then recovered exactly, with no rounding. The forward transform is decimation in frequency and the inverse decimation in time, so no reordering is needed; the pointwise squaring and the factor 2^{−L} are merged into the last forward pass. Each GPU thread carries out the whole squaring for one candidate, and to limit memory traffic it performs five stages at a time on 32 values held in registers (four stages at a time was about 20% slower, three about 50%)."),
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
          ...figure("bigprime", "fig_bigprime.png", 520, "Expected hours of running per proven prime of 101,108 digits after each change described in this section, the time of the sieve included."),
        ];
      })() : []),
    ] : []),
  ] : [p("Not yet run.")]),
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
