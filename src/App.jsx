
import React, { useState } from "react";
import "./App.css";

import LanguageSelection from "./LanguageSelection";
import FormSelection from "./FormSelection";
import UserDetails from "./UserDetails";
import ReviewAnswers from "./ReviewAnswers";
import Receipt from "./Receipt";

function App() {
  const [language, setLanguage] = useState("");
  const [selectedForm, setSelectedForm] = useState("");
  const [details, setDetails] = useState(null);
  const [submitted, setSubmitted] = useState(false);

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
        <UserDetails
          form={selectedForm}
          language={language}
          onContinue={setDetails}
        />
      ) : !submitted ? (
        <ReviewAnswers
          details={details}
          language={language}
          onSubmit={() => setSubmitted(true)}
        />
      ) : (
        <Receipt
          form={selectedForm}
          details={details}
          language={language}
        />
      )}

    </div>
  );
}

export default App;
