// FILE: frontend/src/api.js  (talks to Jyoshna's backend; start it with: uvicorn main:app --port 8000)
// The demo flow runs as a guest, so nobody has to log in. Guest details are deleted after the form is submitted.
const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
const FORMS = import.meta.env.VITE_DEMO_FORMS || "http://127.0.0.1:8001"; // the demo forms: python -m http.server 8001 --directory sample_forms

// The boxes each demo form has. The names are the same ones the form filler types into.
export const FIELDS_FOR = {
  Pension: ["name", "dob", "aadhaar_last4", "address"],
  Scholarship: ["name", "dob", "father_name", "aadhaar_last4"],
  Ration: ["name", "aadhaar_last4", "address"],
  Health: ["name", "dob", "aadhaar_last4", "address"]
};

async function call(path, body, guestToken) {
  let reply;
  try {
    reply = await fetch(API + path, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(guestToken ? { "guest-token": guestToken } : {}) },
      body: JSON.stringify(body || {})
    });
  } catch {
    throw new Error("network"); // the backend is not running
  }
  const data = await reply.json().catch(() => ({}));
  if (!reply.ok) throw new Error(typeof data.detail === "string" ? data.detail : "error");
  return data;
}

// Start the application and save the answers. Returns the session and the saved fields (Aadhaar already masked).
export async function startApplication(form, answers) {
  const name = form.toLowerCase();
  const started = await call("/fill", { form_name: name, government_form_url: `${FORMS}/${name}.html` });
  const fields = FIELDS_FOR[form].map((key) => ({ question_label: key, answer_type: "text", suggested_answer: answers[key] }));
  const saved = await call(`/fields/${started.session_id}`, { fields }, started.guest_token);
  return { id: started.session_id, guest: started.guest_token, fields: saved.fields };
}

// "Confirm and Submit" = yes to every answer, then a final yes, then the form is filled and submitted. Returns the reference number.
export async function submitApplication(session) {
  for (const field of session.fields) {
    await call(`/confirm/${session.id}`, { consent_type: "field", decision: "yes", field_id: field.field_id }, session.guest);
  }
  await call(`/confirm/${session.id}`, { consent_type: "final_submission", decision: "yes" }, session.guest);
  const done = await call(`/submit/${session.id}`, {}, session.guest);
  await call(`/complete/${session.id}`, {}, session.guest);
  return done.reference;
}
