
import React from "react";
import translations from "./translations";

function Receipt({ form, details, language, reference }) {
  const t = translations[language] || translations.English;

  const formNames = {
    English: {
      Pension: "Pension",
      Scholarship: "Scholarship",
      Ration: "Ration",
      Health: "Health"
    },

    Kannada: {
      Pension: "ಪಿಂಚಣಿ",
      Scholarship: "ವಿದ್ಯಾರ್ಥಿವೇತನ",
      Ration: "ಪಡಿತರ",
      Health: "ಆರೋಗ್ಯ"
    },

    Hindi: {
      Pension: "पेंशन",
      Scholarship: "छात्रवृत्ति",
      Ration: "राशन",
      Health: "स्वास्थ्य"
    }
  };

  return (
    <div className="receipt-page">
      <h2>✅ {t.success}</h2>

      <h3>{t.receipt}</h3>

      <hr />

      <p>
        <strong>{t.applicationId}:</strong> {reference}
      </p>

      <p>
        <strong>{t.formType}:</strong>{" "}
        {formNames[language]?.[form] || form}
      </p>

      <p>
        <strong>{t.applicant}:</strong> {details.name}
      </p>

      <p>
        <strong>{t.mobile}:</strong> {details.mobile}
      </p>

      <p>
        <strong>{t.status}:</strong> {t.submitted}
      </p>

      <hr />

      <button onClick={() => window.print()}>
        🖨️ {t.print}
      </button>
    </div>
  );
}

export default Receipt;
