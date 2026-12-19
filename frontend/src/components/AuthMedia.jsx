import { useState } from "react";
import { useBlobUrl } from "../hooks/useBlobUrl";

const note = { background: "#0f0f1a", borderRadius: 8, padding: 20, textAlign: "center", color: "#718096", fontSize: 13 };

// <img> for a file that needs the login token
export function AuthImage({ path, alt = "", style, fallback = null }) {
  const { url, error } = useBlobUrl(path);
  if (error) return fallback;
  if (!url) return <div style={{ ...style, background: "#0f0f1a", minHeight: 40, opacity: 0.5 }} />;
  return <img src={url} alt={alt} style={style} />;
}

function Player({ url, type, style, fileName }) {
  const [failed, setFailed] = useState(false);
  const extension = type.includes("webm") ? "webm" : "mp4";
  return (
    <div>
      {failed ? (
        <div style={note}>
          Your browser cannot play this clip (it was saved in an older format).
          Use the download link and open it with VLC or Windows Media Player.
        </div>
      ) : (
        <video src={url} controls onError={() => setFailed(true)} style={style} />
      )}
      <a href={url} download={`${fileName}.${extension}`} style={{ color: "#4299e1", fontSize: 12, display: "inline-block", marginTop: 6 }}>
        Download clip
      </a>
    </div>
  );
}

// <video> for a file that needs the login token
export function AuthVideo({ path, style, fileName = "clip", fallback = null }) {
  const { url, type, error } = useBlobUrl(path);
  if (error) return fallback || <div style={note}>The video file could not be loaded.</div>;
  if (!url) return <div style={note}>Loading video...</div>;
  return <Player key={url} url={url} type={type} style={style} fileName={fileName} />;
}
