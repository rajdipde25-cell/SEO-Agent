import { useMemo, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";
import { WorkspacePicker } from "../components/WorkspacePicker";
import { EmptyState } from "../components/ui/EmptyState";
import { GlassPanel } from "../components/ui/GlassPanel";
import { LoadingState } from "../components/ui/LoadingState";
import { PageHeader } from "../components/ui/PageHeader";
import { usePages } from "../api/queries";
import type { PageNode, UUID } from "../api/types";

interface GraphNode {
  id: string;
  name: string;
  depth: number;
  status: number | null;
}

interface GraphLink {
  source: string;
  target: string;
}

function linksFromPage(page: PageNode): string[] {
  const data = page.link_graph_data || {};
  const candidates = [data.links, data.outgoing_links, data.internal_links, data.targets].find(Array.isArray);
  return (candidates || []).filter((value): value is string => typeof value === "string");
}

export default function LinkGraph() {
  const [websiteId, setWebsiteId] = useState<UUID | undefined>();
  const [scanId, setScanId] = useState<UUID | undefined>();
  const pages = usePages(scanId);

  const graph = useMemo(() => {
    const rows = pages.data || [];
    const nodes: GraphNode[] = rows.map((page) => ({
      id: page.url,
      name: page.url.replace(/^https?:\/\//, ""),
      depth: page.depth,
      status: page.status_code
    }));
    const urlSet = new Set(nodes.map((node) => node.id));
    const links: GraphLink[] = rows.flatMap((page) =>
      linksFromPage(page)
        .filter((target) => urlSet.has(target))
        .map((target) => ({ source: page.url, target }))
    );
    return { nodes, links };
  }, [pages.data]);

  return (
    <>
      <PageHeader eyebrow="Link Graph" title="Crawl topology with status-aware depth." description="Visualizes page nodes and backend link graph payloads from the selected scan." />
      <GlassPanel className="mb-6 p-5">
        <WorkspacePicker websiteId={websiteId} setWebsiteId={setWebsiteId} scanId={scanId} setScanId={setScanId} />
      </GlassPanel>
      {pages.isLoading ? <LoadingState label="Loading crawl graph" /> : null}
      {!pages.isLoading && graph.nodes.length ? (
        <GlassPanel className="h-[680px] overflow-hidden p-2">
          <ForceGraph2D
            graphData={graph}
            nodeLabel={(node: any) => node.name}
            nodeAutoColorBy="depth"
            linkColor={() => "rgba(95,123,138,0.28)"}
            nodeCanvasObject={(node: any, ctx, globalScale) => {
              const size = Math.max(4, 9 / globalScale);
              ctx.beginPath();
              ctx.arc(node.x, node.y, size, 0, 2 * Math.PI, false);
              ctx.fillStyle = node.status && node.status >= 400 ? "#e11d48" : "#3aaeba";
              ctx.fill();
              if (globalScale > 1.5) {
                ctx.font = `${11 / globalScale}px Inter`;
                ctx.fillStyle = "#263b46";
                ctx.fillText(node.name.slice(0, 48), node.x + size + 2, node.y + 2);
              }
            }}
          />
        </GlassPanel>
      ) : null}
      {!pages.isLoading && !graph.nodes.length ? <EmptyState title="No crawl graph returned" description="Select a scan with crawled page nodes. The frontend renders topology only from backend page/link data." /> : null}
    </>
  );
}
