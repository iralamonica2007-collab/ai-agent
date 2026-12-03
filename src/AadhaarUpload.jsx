
import React, { useState, useRef, useEffect } from "react";
import translations from "./translations";

function AadhaarUpload({ language, onUpload }) {
  const [aadhaar, setAadhaar] = useState(null);
  const [supporting, setSupporting] = useState(null);
  const [cameraFor, setCameraFor] = useState("");
  const [cameraError, setCameraError] = useState("");

  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const aadhaarGallery = useRef(null);
  const supportingGallery = useRef(null);

  const t = translations[language] || translations.English;

  useEffect(() => {
    if (!cameraFor) return;

    let cancelled = false;

    async function openCamera() {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment" },
          audio: false
        });

        if (cancelled) {
          stream.getTracks().forEach(track => track.stop());
          return;
        }

        streamRef.current = stream;
        videoRef.current.srcObject = stream;
        await videoRef.current.play();

      } catch (error) {
        setCameraError("Camera access failed. Please allow camera permission.");
      }
    }

    openCamera();

    return () => {
      cancelled = true;

      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
        streamRef.current = null;
      }
    };
  }, [cameraFor]);

  function capturePhoto() {
    const video = videoRef.current;

    if (!video || !video.videoWidth) {
      setCameraError("Camera is not ready. Please try again.");
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");
    context.drawImage(video, 0, 0);

    canvas.toBlob((blob) => {
      if (!blob) return;

      const photo = new File(
        [blob],
        `${cameraFor}-photo.jpg`,
        { type: "image/jpeg" }
      );

      if (cameraFor === "aadhaar") {
        setAadhaar(photo);
      } else {
        setSupporting(photo);
      }

      setCameraFor("");
      setCameraError("");
    }, "image/jpeg");
  }

  function saveDocuments() {
    onUpload({ aadhaar, supporting });
  }

  return (
    <div>
      <h2>{t.uploadDocuments}</h2>

      <h3>{t.aadhaar}</h3>
      <p>Take a photo using the camera. Gallery upload is optional.</p>

      <button onClick={() => {
        setCameraError("");
        setCameraFor("aadhaar");
      }}>
        📷 Take Photo Using Camera
      </button>

      <button onClick={() => aadhaarGallery.current.click()}>
        🖼️ Upload from Phone (Optional)
      </button>

      <input
        type="file"
        accept="image/*"
        hidden
        ref={aadhaarGallery}
        onChange={(e) => setAadhaar(e.target.files[0] || null)}
      />

      <p>{aadhaar ? `Selected: ${aadhaar.name}` : "No photo selected"}</p>

      <hr />

      <h3>{t.supporting}</h3>
      <p>Take a photo using the camera. Gallery upload is optional.</p>

      <button onClick={() => {
        setCameraError("");
        setCameraFor("supporting");
      }}>
        📷 Take Photo Using Camera
      </button>

      <button onClick={() => supportingGallery.current.click()}>
        🖼️ Upload from Phone (Optional)
      </button>

      <input
        type="file"
        accept="image/*"
        hidden
        ref={supportingGallery}
        onChange={(e) => setSupporting(e.target.files[0] || null)}
      />

      <p>{supporting ? `Selected: ${supporting.name}` : "No photo selected"}</p>

      {cameraFor && (
        <div>
          <h3>Camera Preview</h3>

          <video
            ref={videoRef}
            autoPlay
            playsInline
            style={{
              width: "100%",
              maxWidth: "400px",
              borderRadius: "10px"
            }}
          />

          <br />

          <button onClick={capturePhoto}>
            📸 Capture Photo
          </button>

          <button onClick={() => setCameraFor("")}>
            Cancel
          </button>
        </div>
      )}

      {cameraError && (
        <p style={{ color: "red" }}>{cameraError}</p>
      )}

      <br />

      <button onClick={saveDocuments}>
        Save Documents
      </button>
    </div>
  );
}

export default AadhaarUpload;
