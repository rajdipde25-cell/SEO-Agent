import { useMemo, useState } from "react";
import type { ReactNode } from "react";
import { ArrowUpDown, Search } from "lucide-react";
import { cn } from "./cn";
import { GlassPanel } from "./GlassPanel";

export interface Column<T> {
  key: keyof T | string;
  label: string;
  sortable?: boolean;
  render?: (row: T) => ReactNode;
  width?: string;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  data: T[];
  getRowKey: (row: T, index: number) => string;
  searchPlaceholder?: string;
  searchValue?: string;
  onSearchChange?: (value: string) => void;
  emptyLabel?: string;
  virtualizeAfter?: number;
}

const ROW_HEIGHT = 64;
const VIEWPORT_HEIGHT = 512;

export function DataTable<T>({
  columns,
  data,
  getRowKey,
  searchPlaceholder = "Search",
  searchValue = "",
  onSearchChange,
  emptyLabel = "No records",
  virtualizeAfter = 80
}: DataTableProps<T>) {
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [sortAsc, setSortAsc] = useState(true);
  const [scrollTop, setScrollTop] = useState(0);

  const processed = useMemo(() => {
    const rows = [...data];
    if (sortKey) {
      rows.sort((a, b) => {
        const av = (a as Record<string, unknown>)[sortKey];
        const bv = (b as Record<string, unknown>)[sortKey];
        const result = String(av ?? "").localeCompare(String(bv ?? ""), undefined, { numeric: true, sensitivity: "base" });
        return sortAsc ? result : -result;
      });
    }
    return rows;
  }, [data, sortAsc, sortKey]);

  const isVirtual = processed.length > virtualizeAfter;
  const start = isVirtual ? Math.max(0, Math.floor(scrollTop / ROW_HEIGHT) - 4) : 0;
  const visibleCount = isVirtual ? Math.ceil(VIEWPORT_HEIGHT / ROW_HEIGHT) + 8 : processed.length;
  const visibleRows = processed.slice(start, start + visibleCount);
  const topSpacer = start * ROW_HEIGHT;
  const bottomSpacer = Math.max(0, (processed.length - start - visibleRows.length) * ROW_HEIGHT);

  const sortBy = (key: string) => {
    setSortKey((current) => {
      if (current === key) {
        setSortAsc((value) => !value);
        return current;
      }
      setSortAsc(true);
      return key;
    });
  };

  return (
    <GlassPanel className="overflow-hidden">
      {onSearchChange ? (
        <div className="border-b border-obsidian-200 p-4">
          <label className="relative block max-w-sm">
            <span className="sr-only">{searchPlaceholder}</span>
            <Search aria-hidden className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-obsidian-400" />
            <input
              value={searchValue}
              onChange={(event) => onSearchChange(event.target.value)}
              placeholder={searchPlaceholder}
              className="focus-ring h-10 w-full rounded-card border border-obsidian-300 bg-white pl-10 pr-4 text-sm"
            />
          </label>
        </div>
      ) : null}
      <div
        className={cn("overflow-auto", isVirtual ? "max-h-[512px]" : "")}
        onScroll={(event) => setScrollTop(event.currentTarget.scrollTop)}
      >
        <table className="w-full min-w-[760px] border-collapse text-left text-sm">
          <thead className="sticky top-0 z-10 bg-obsidian-100">
            <tr className="border-b border-obsidian-200">
              {columns.map((column) => (
                <th key={String(column.key)} style={{ width: column.width }} className="px-5 py-3 text-xs font-bold uppercase tracking-[0.12em] text-obsidian-500">
                  {column.sortable ? (
                    <button className="focus-ring inline-flex items-center gap-2 rounded-lg" onClick={() => sortBy(String(column.key))}>
                      {column.label}
                      <ArrowUpDown aria-hidden className="h-3.5 w-3.5" />
                    </button>
                  ) : (
                    column.label
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {topSpacer > 0 ? (
              <tr aria-hidden>
                <td colSpan={columns.length} style={{ height: topSpacer }} />
              </tr>
            ) : null}
            {visibleRows.map((row, index) => (
              <tr key={getRowKey(row, start + index)} className="border-b border-obsidian-100 transition-colors even:bg-obsidian-50/60 hover:bg-aqua-50">
                {columns.map((column) => (
                  <td key={String(column.key)} className="px-5 py-4 align-middle text-obsidian-700">
                    {column.render ? column.render(row) : String((row as Record<string, unknown>)[String(column.key)] ?? "")}
                  </td>
                ))}
              </tr>
            ))}
            {bottomSpacer > 0 ? (
              <tr aria-hidden>
                <td colSpan={columns.length} style={{ height: bottomSpacer }} />
              </tr>
            ) : null}
            {processed.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="px-5 py-16 text-center text-sm font-medium text-obsidian-500">
                  {emptyLabel}
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </GlassPanel>
  );
}
