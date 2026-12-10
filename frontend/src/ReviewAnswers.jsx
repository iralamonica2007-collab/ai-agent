
import React from "react";
import translations from "./translations";

function ReviewAnswers({ details, language, onSubmit }) {
  const t = translations[language] || translations.English;

  return (
    <div className="review-page">
      <h2>{t.review}</h2>

      <h3>{t.userDetails}</h3>

      <p>
        <strong>{t.fullName}:</strong> {details.name}
      </p>

      <p>
        <strong>{t.age}:</strong> {details.age}
      </p>

      <p>
        <strong>{t.mobile}:</strong> {details.mobile}
      </p>

      <p>
        <strong>{t.address}:</strong> {details.address}
      </p>

      <hr />

      <h3>{t.uploadDocuments}</h3>

      <p>
        <strong>{t.aadhaar}:</strong>{" "}
        {details.documents.aadhaar?.name}
      </p>

      <p>
        <strong>{t.supporting}:</strong>{" "}
        {details.documents.supporting?.name}
      </p>

      <br />

      <button onClick={onSubmit}>
        {t.confirm}
      </button>
    </div>
  );
}

export default ReviewAnswers;
