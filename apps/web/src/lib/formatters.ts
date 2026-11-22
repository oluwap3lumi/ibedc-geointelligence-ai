const numberFormatter = new Intl.NumberFormat("en-NG", { maximumFractionDigits: 0 });
const decimalFormatter = new Intl.NumberFormat("en-NG", {
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
});

function formatNumber(value: number): string {
  return numberFormatter.format(value);
}

function formatPercent(value: number, maximumFractionDigits = 1): string {
  return new Intl.NumberFormat("en-NG", {
    style: "percent",
    maximumFractionDigits,
  }).format(value);
}

function formatCoverage(used: number, eligible: number): string {
  return `${formatNumber(used)} of ${formatNumber(eligible)} records`;
}

function formatRecordedRating(value: number): string {
  return `${decimalFormatter.format(value)} probable MVA`;
}

export { formatCoverage, formatNumber, formatPercent, formatRecordedRating };
