import { useRef, useState } from "react";
import { FileCheck2, Trash2, Upload } from "lucide-react";

import { ApiError, rescueApi } from "../services/api";
import type { ArtifactType, UploadedArtifactResponse } from "../services/types";

interface ArtifactUploadPanelProps {
  missionId: string;
  artifactType: ArtifactType;
  title: string;
  accept: string;
  artifacts: UploadedArtifactResponse[];
  onUploaded: () => Promise<void>;
}

export function ArtifactUploadPanel({
  missionId,
  artifactType,
  title,
  accept,
  artifacts,
  onUploaded,
}: ArtifactUploadPanelProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const filtered = artifacts.filter((a) => a.artifact_type === artifactType);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await rescueApi.uploadArtifact(missionId, artifactType, file);
      await onUploaded();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  const handleDelete = async (artifactId: number) => {
    setDeletingId(artifactId);
    setError(null);
    try {
      await rescueApi.deleteArtifact(missionId, artifactId);
      await onUploaded();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Delete failed.");
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900/70 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">{title}</h3>
          <p className="text-xs text-slate-400">
            Preserves original bytes & SHA-256 in SQLite ({accept})
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded bg-sky-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-sky-500">
          <Upload className="h-3.5 w-3.5" />
          <span>{uploading ? "Uploading..." : "Upload File"}</span>
          <input
            ref={inputRef}
            type="file"
            accept={accept}
            disabled={uploading}
            onChange={(e) => void handleFileChange(e)}
            className="hidden"
          />
        </label>
      </div>

      {error && (
        <div className="rounded border border-red-500/50 bg-red-950/50 px-3 py-2 text-xs text-red-200">
          {error}
        </div>
      )}

      {filtered.length === 0 ? (
        <p className="text-xs text-slate-400">
          No {artifactType} files uploaded for {missionId} yet.
        </p>
      ) : (
        <ul className="space-y-1.5 text-xs">
          {filtered.map((item) => (
            <li
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-950/70 px-3 py-2"
            >
              <span className="inline-flex items-center gap-1.5 font-mono text-sky-300">
                <FileCheck2 className="h-3.5 w-3.5 text-emerald-400" />
                {item.filename}
              </span>
              <div className="flex items-center gap-3">
                <span className="font-mono text-slate-400">
                  {(item.size_bytes / 1024).toFixed(1)} KB • sha256:{item.sha256.slice(0, 10)}…
                </span>
                <button
                  type="button"
                  disabled={deletingId === item.id}
                  onClick={() => void handleDelete(item.id)}
                  title={`Delete ${item.filename}`}
                  className="rounded border border-slate-800 p-1 text-slate-400 transition hover:border-red-500/50 hover:bg-red-950/50 hover:text-red-300 disabled:opacity-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
