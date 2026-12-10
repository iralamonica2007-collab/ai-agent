
import React, { useState } from "react";
import "./App.css";

import LanguageSelection from "./LanguageSelection";
import FormSelection from "./FormSelection";
import UserDetails from "./UserDetails";
import ReviewAnswers from "./ReviewAnswers";
import Receipt from "./Receipt";
import translations from "./translations";
import { startApplication, submitApplication } from "./api";

function App() {
  const [language, setLanguage] = useState("");
  const [selectedForm, setSelectedForm] = useState("");
  const [details, setDetails] = useState(null);
  const [session, setSession] = useState(null);
  const [reference, setReference] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const t = translations[language] || translations.English;

  // Details entered: create the application on the backend and save the answers
  async function handleDetails(entered) {
    setBusy(true);
    setError("");
    try {
      setSession(await startApplication(selectedForm, { name: entered.name, dob: entered.dob, father_name: entered.fatherName, aadhaar_last4: entered.aadhaarLast4, address: entered.address }));
      setDetails(entered);
    } catch (e) {
      setError(e.message === "network" ? t.apiError : e.message);
    }
    setBusy(false);
  }

  // "Confirm and Submit": yes to every answer, then the backend fills and submits the form
  async function handleSubmit() {
    setBusy(true);
    setError("");
    try {
      setReference(await submitApplication(session));
    } catch (e) {
      setError(e.message === "network" ? t.apiError : e.message);
    }
    setBusy(false);
  }

  return (
    <div className="app-container">

      {!language ? (
        <LanguageSelection
          onSelect={setLanguage}
        />
      ) : !selectedForm ? (
        <FormSelection
          language={language}
          onBack={() => setLanguage("")}
          onYes={setSelectedForm}
        />
      ) : !details ? (
        <>
          <UserDetails
            form={selectedForm}
            language={language}
            onContinue={handleDetails}
          />
          {busy && <p>{t.submitting}</p>}
          {error && <p style={{ color: "red" }}>{error}</p>}
        </>
      ) : !reference ? (
        <ReviewAnswers
          details={details}
          language={language}
          onSubmit={handleSubmit}
          error={error}
          busy={busy}
        />
      ) : (
        <Receipt
          form={selectedForm}
          details={details}
          language={language}
          reference={reference}
        />
      )}

    </div>
  );
}

export default App;
