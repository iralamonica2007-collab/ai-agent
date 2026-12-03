import React, { useState } from "react";

function FormSelection({ onBack, onYes }) {
  const [form, setForm] = useState("");

  return (
    <div>
      <h2>Select Government Form</h2>

      <button onClick={() => setForm("Pension")}>Pension</button>
      <button onClick={() => setForm("Scholarship")}>Scholarship</button>
      <button onClick={() => setForm("Ration")}>Ration</button>
      <button onClick={() => setForm("Health")}>Health</button>

      {form && (
        <div>
          <h3>Do you want the {form} form?</h3>

          <button onClick={() => onYes(form)}>Yes</button>
          <button onClick={() => setForm("")}>No</button>
        </div>
      )}

      <button onClick={onBack}>Back</button>
    </div>
  );
}

export default FormSelection;