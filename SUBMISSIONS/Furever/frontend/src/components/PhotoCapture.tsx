import { useEffect, useMemo } from "react";

interface PhotoCaptureProps {
  id: string;
  file: File | null | undefined;
  onChange: (file: File | null) => void;
  disabled?: boolean;
  help: string;
  alt: string;
  title?: string;
}

/** Shared camera/file input with preview and retake behavior for every photo workflow. */
export function PhotoCapture({ id, file, onChange, disabled = false, help, alt, title = "Dog photo" }: PhotoCaptureProps) {
  const preview = useMemo(() => file ? URL.createObjectURL(file) : "", [file]);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  return <>
    <label className="capture-field" htmlFor={id}>
      <span className="capture-field-title">{title}</span>
      <span className="file-picker">
        <input id={id} type="file" disabled={disabled} accept="image/jpeg,image/png,image/webp,image/heic" capture="environment" aria-describedby={`${id}-help`} onChange={(event) => onChange(event.target.files?.[0] ?? null)} />
        <span className="file-picker-icon" aria-hidden="true">＋</span>
        <strong>{file ? file.name : "Choose a clear dog photo"}</strong>
        <span className="file-picker-action">{file ? "Choose another photo" : "Take or choose a photo"}</span>
      </span>
      <small id={`${id}-help`}>{help}</small>
    </label>
    {preview && <div className="registry-preview capture-photo-preview"><img src={preview} alt={alt} /></div>}
  </>;
}
