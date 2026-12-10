
import React, { useState } from "react";
import AadhaarUpload from "./AadhaarUpload";
import translations from "./translations";
import { FIELDS_FOR } from "./api";

function UserDetails({ form, language, onContinue }) {
  const [name, setName] = useState("");
  const [age, setAge] = useState("");
  const [mobile, setMobile] = useState("");
  const [address, setAddress] = useState("");
  const [dob, setDob] = useState("");
  const [fatherName, setFatherName] = useState("");
  const [aadhaarLast4, setAadhaarLast4] = useState("");
  const need = FIELDS_FOR[form] || [];

  const [documents, setDocuments] = useState({
    aadhaar: null,
    supporting: null
  });

  const [error, setError] = useState("");

  const t = translations[language] || translations.English;

  function handleContinue() {
    if (!name.trim() || !age || !mobile || (need.includes("address") && !address.trim()) || (need.includes("father_name") && !fatherName.trim())) {
      setError(t.fillFields);
      return;
    }

    if (!/^\d{10}$/.test(mobile)) {
      setError(t.validMobile);
      return;
    }

    if (need.includes("dob") && !/^\d{2}\/\d{2}\/\d{4}$/.test(dob)) {
      setError(t.validDob);
      return;
    }

    if (!/^\d{4}$/.test(aadhaarLast4)) {
      setError(t.validAadhaar);
      return;
    }

    setError("");

    onContinue({
      name,
      age,
      mobile,
      address,
      dob,
      fatherName,
      aadhaarLast4,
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

      {need.includes("dob") && (
        <>
          <input
            type="text"
            placeholder={t.dob}
            value={dob}
            onChange={(e) => setDob(e.target.value)}
          />
          <br /><br />
        </>
      )}

      {need.includes("father_name") && (
        <>
          <input
            type="text"
            placeholder={t.fatherName}
            value={fatherName}
            onChange={(e) => setFatherName(e.target.value)}
          />
          <br /><br />
        </>
      )}

      <input
        type="text"
        inputMode="numeric"
        maxLength={4}
        placeholder={t.aadhaarLast4}
        value={aadhaarLast4}
        onChange={(e) => setAadhaarLast4(e.target.value.replace(/\D/g, ""))}
      />

      <br /><br />

      {need.includes("address") && (
        <textarea
          placeholder={t.address}
          value={address}
          onChange={(e) => setAddress(e.target.value)}
        />
      )}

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
