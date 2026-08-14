import type { Dispatch, SetStateAction } from "react";
import { useEffect } from "react";
import { SelectField } from "./ui/Field";
import { useScans, useWebsites } from "../api/queries";
import type { UUID } from "../api/types";

interface WorkspacePickerProps {
  websiteId?: UUID;
  setWebsiteId: Dispatch<SetStateAction<UUID | undefined>>;
  scanId?: UUID;
  setScanId?: Dispatch<SetStateAction<UUID | undefined>>;
}

export function WorkspacePicker({ websiteId, setWebsiteId, scanId, setScanId }: WorkspacePickerProps) {
  const websites = useWebsites();
  const scans = useScans(websiteId);

  useEffect(() => {
    if (!websiteId && websites.data?.[0]) {
      setWebsiteId(websites.data[0].id);
    }
  }, [setWebsiteId, websiteId, websites.data]);

  useEffect(() => {
    if (setScanId && scans.data?.[0] && !scanId) {
      setScanId(scans.data[0].id);
    }
  }, [scanId, scans.data, setScanId]);

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <SelectField label="Website" value={websiteId || ""} onChange={(event) => setWebsiteId(event.target.value || undefined)}>
        <option value="">Select website</option>
        {(websites.data || []).map((website) => (
          <option key={website.id} value={website.id}>
            {website.name}
          </option>
        ))}
      </SelectField>
      {setScanId ? (
        <SelectField label="Audit" value={scanId || ""} onChange={(event) => setScanId(event.target.value || undefined)}>
          <option value="">Select audit</option>
          {(scans.data || []).map((scan) => (
            <option key={scan.id} value={scan.id}>
              {scan.status} - {scan.started_at ? new Date(scan.started_at).toLocaleString() : scan.id.slice(0, 8)}
            </option>
          ))}
        </SelectField>
      ) : null}
    </div>
  );
}
