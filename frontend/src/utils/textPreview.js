/** Client-side live text inspection and CSV/TXT/JSON batch file parsing helpers. */

const TANGLISH_MARKERS = new Set([
  'enna', 'epdi', 'eppadi', 'enga', 'inge', 'ange', 'yen', 'un', 'unga', 'ungalukku',
  'enakku', 'sollu', 'sollunga', 'paaru', 'paathiya', 'iruka', 'irukku', 'illa', 'illai',
  'venum', 'vendaam', 'venam', 'kudunga', 'anuppu', 'anupunga', 'anupu', 'aagum',
  'vandhuruku', 'irundhu', 'panni', 'panna', 'da', 'di', 'bro', 'dei', 'poda', 'podi',
  'loosu', 'lusu', 'muttal', 'kena', 'panni', 'naaye', 'saavu', 'sethupo', 'machan',
  'machi', 'thala', 'nanba', 'romba', 'semma', 'nalla', 'konjam', 'ippo', 'eppo',
  'naalaiku', 'veetuku', 'ivan', 'avan', 'aval', 'unna', 'unaku', 'enaku', 'nee', 'naan',
  'thollai', 'dubakoor', 'wasteu', 'badava', 'poramboku', 'somberi', 'vanakkam'
]);

const LEET_MAP = { '0': 'o', '1': 'i', '3': 'e', '4': 'a', '5': 's', '7': 't', '@': 'a', '$': 's', '!': 'i' };

export function computeLiveTextMetrics(text = '') {
  const raw = String(text);
  const chars = raw.length;
  const trimmed = raw.trim();
  const words = trimmed ? trimmed.split(/\s+/) : [];
  const lowerWords = words.map((w) => w.toLowerCase().replace(/[^\w\u0B80-\u0BFF]/g, '')).filter(Boolean);

  const hasTamil = /[\u0B80-\u0BFF]/.test(raw);
  const tanglishHits = lowerWords.filter((w) => TANGLISH_MARKERS.has(w));
  const englishHits = lowerWords.filter((w) => !TANGLISH_MARKERS.has(w) && !/[\u0B80-\u0BFF]/.test(w));

  let language = 'English';
  if (hasTamil && (englishHits.length > 0 || tanglishHits.length > 0)) language = 'Mixed (English+Tamil)';
  else if (hasTamil) language = 'Tamil';
  else if (tanglishHits.length > 0 && englishHits.length > 0) language = 'Mixed (English+Tanglish)';
  else if (tanglishHits.length > 0) language = 'Tanglish';

  const repeatedTokens = words.filter((w) => /(.)\1{2,}/i.test(w));
  const leetTokens = words.filter((w) => /[a-z]/i.test(w) && Object.keys(LEET_MAP).some((k) => w.includes(k)));

  const normalizedWords = words.map((w) => {
    let cur = w.toLowerCase().replace(/(.)\1{2,}/g, '$1$1');
    if (/[a-z]/.test(cur)) {
      cur = cur.replace(/[013457@$!]/g, (m) => LEET_MAP[m] || m);
    }
    return cur;
  });

  const urls = raw.match(/https?:\/\/[^\s,;]+|www\.[^\s,;]+/g) || [];

  return {
    charCount: chars,
    wordCount: words.length,
    detectedLanguage: words.length ? language : 'N/A',
    repeatedTokens,
    leetTokens,
    normalizedPreview: normalizedWords.join(' '),
    detectedUrls: Array.from(new Set(urls)),
  };
}

export function parseCsvLine(line) {
  const result = [];
  let cur = '';
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === ',' && !inQuotes) {
      result.push(cur);
      cur = '';
    } else {
      cur += ch;
    }
  }
  result.push(cur);
  return result;
}

export function parseUploadedDataset(fileName, content) {
  const ext = fileName.split('.').pop()?.toLowerCase();
  let rows = [];
  let columns = [];

  if (ext === 'txt') {
    columns = ['text'];
    rows = content
      .split(/\r?\n/)
      .map((line, i) => ({ id: String(i + 1), text: line.trim() }));
  } else if (ext === 'json') {
    const parsed = JSON.parse(content);
    const arr = Array.isArray(parsed) ? parsed : Array.isArray(parsed.records) ? parsed.records : [parsed];
    const colSet = new Set();
    arr.forEach((item) => {
      if (item && typeof item === 'object') Object.keys(item).forEach((k) => colSet.add(k));
    });
    columns = Array.from(colSet);
    rows = arr.map((item, i) => (typeof item === 'string' ? { id: String(i + 1), text: item } : { id: item?.id ?? String(i + 1), ...item }));
    if (columns.length === 0) columns = ['text'];
  } else {
    // CSV
    const lines = content.split(/\r?\n/).filter((l) => l.length > 0 && !l.trim().startsWith('#'));
    if (lines.length === 0) return { columns: [], rows: [], summary: { total: 0, missing: 0, duplicates: 0, invalid: 0 } };
    columns = parseCsvLine(lines[0]).map((c) => c.trim());
    for (let i = 1; i < lines.length; i++) {
      const vals = parseCsvLine(lines[i]);
      const obj = { id: String(i) };
      columns.forEach((col, ci) => {
        obj[col] = vals[ci] ?? '';
      });
      rows.push(obj);
    }
  }

  return { columns, rows };
}

export function inspectDatasetQuality(rows, textCol) {
  let missing = 0;
  let invalid = 0;
  const seen = new Set();
  let duplicates = 0;

  rows.forEach((r) => {
    const val = r?.[textCol];
    if (val === undefined || val === null || String(val).trim() === '') {
      missing++;
    } else {
      const s = String(val).trim().toLowerCase();
      if (s.length < 2) invalid++;
      if (seen.has(s)) duplicates++;
      else seen.add(s);
    }
  });

  return {
    totalRecords: rows.length,
    missingValues: missing,
    duplicateRecords: duplicates,
    invalidEntries: invalid,
  };
}
