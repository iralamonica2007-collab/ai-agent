import React, { useState } from "react";

function FormSelection({ language, onBack, onYes }) {
  const [form, setForm] = useState("");

  const translations = {
    English: {
      title: "Select Government Form",
      Pension: "Pension",
      Scholarship: "Scholarship",
      Ration: "Ration",
      Health: "Health",
      pensionDesc: "Pension Application",
      scholarshipDesc: "Student Scholarship",
      rationDesc: "Ration Card Application",
      healthDesc: "Health Scheme Application",
      question: "Do you want this form?",
      yes: "Yes",
      no: "No",
      back: "Back"
    },

    Kannada: {
      title: "ಸರ್ಕಾರಿ ಅರ್ಜಿಯನ್ನು ಆಯ್ಕೆಮಾಡಿ",
      Pension: "ಪಿಂಚಣಿ",
      Scholarship: "ವಿದ್ಯಾರ್ಥಿವೇತನ",
      Ration: "ಪಡಿತರ",
      Health: "ಆರೋಗ್ಯ",
      pensionDesc: "ಪಿಂಚಣಿ ಅರ್ಜಿ",
      scholarshipDesc: "ವಿದ್ಯಾರ್ಥಿವೇತನ ಅರ್ಜಿ",
      rationDesc: "ಪಡಿತರ ಚೀಟಿ ಅರ್ಜಿ",
      healthDesc: "ಆರೋಗ್ಯ ಯೋಜನೆ ಅರ್ಜಿ",
      question: "ನಿಮಗೆ ಈ ಅರ್ಜಿ ಬೇಕೇ?",
      yes: "ಹೌದು",
      no: "ಇಲ್ಲ",
      back: "ಹಿಂದೆ"
    },

    Hindi: {
      title: "सरकारी फॉर्म चुनें",
      Pension: "पेंशन",
      Scholarship: "छात्रवृत्ति",
      Ration: "राशन",
      Health: "स्वास्थ्य",
      pensionDesc: "पेंशन आवेदन",
      scholarshipDesc: "छात्रवृत्ति आवेदन",
      rationDesc: "राशन कार्ड आवेदन",
      healthDesc: "स्वास्थ्य योजना आवेदन",
      question: "क्या आपको यह फॉर्म चाहिए?",
      yes: "हाँ",
      no: "नहीं",
      back: "वापस"
    }
  };

  const t = translations[language] || translations.English;

  const forms = [
    { name: "Pension", icon: "👵", description: t.pensionDesc },
    { name: "Scholarship", icon: "🎓", description: t.scholarshipDesc },
    { name: "Ration", icon: "🍚", description: t.rationDesc },
    { name: "Health", icon: "🏥", description: t.healthDesc }
  ];

  return (
    <div className="form-page">
      <h2>{t.title}</h2>

      <div className="form-container">
        {forms.map((item) => (
          <div
            className="form-card"
            key={item.name}
            onClick={() => setForm(item.name)}
          >
            <h1>{item.icon}</h1>
            <h3>{t[item.name]}</h3>
            <p>{item.description}</p>
          </div>
        ))}
      </div>

      {form && (
        <div>
          <h3>{t.question}</h3>
          <button onClick={() => onYes(form)}>{t.yes}</button>
          <button onClick={() => setForm("")}>{t.no}</button>
        </div>
      )}

      <button onClick={onBack}>{t.back}</button>
    </div>
  );
}

export default FormSelection;