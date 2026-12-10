
import React, { useState } from "react";
import AadhaarUpload from "./AadhaarUpload";
import translations from "./translations";

function UserDetails({ form, language, onContinue }) {
  const [name, setName] = useState("");
  const [age, setAge] = useState("");
  const [mobile, setMobile] = useState("");
  const [address, setAddress] = useState("");

  const [documents, setDocuments] = useState({
    aadhaar: null,
    supporting: null
  });

  const [error, setError] = useState("");

  const t = translations[language] || translations.English;

  function handleContinue() {
    if (!name.trim() || !age || !mobile || !address.trim()) {
      setError(t.fillFields);
      return;
    }

    if (!/^\d{10}$/.test(mobile)) {
      setError(t.validMobile);
      return;
    }

    setError("");

    onContinue({
      name,
      age,
      mobile,
      address,
      documents
    });
  }

  return (
    <div>
      <h2>{form} {t.applicationForm}</h2>
      <h3>{t.userDetails}</h3>

      <input
        type="text"
        placeholder={t.fullName}
        value={name}
        onChange={(e) => setName(e.target.value)}
      />

      <br /><br />

      <input
        type="number"
        placeholder={t.age}
        value={age}
        onChange={(e) => setAge(e.target.value)}
      />

      <br /><br />

      <input
        type="tel"
        placeholder={t.mobile}
        value={mobile}
        onChange={(e) => setMobile(e.target.value)}
      />

      <br /><br />

      <textarea
        placeholder={t.address}
        value={address}
        onChange={(e) => setAddress(e.target.value)}
      />

      <AadhaarUpload
        language={language}
        onUpload={setDocuments}
      />

      <p style={{ color: "red" }}>{error}</p>

      <button onClick={handleContinue}>
        {t.continue}
      </button>
    </div>
  );
}

export default UserDetails;
