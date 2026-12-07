// FILE: sample_forms/form.js  (Raju)
// What it does : Shared code for the 3 demo forms (pension, scholarship, ration).
// Where it starts: each form page calls startForm("PEN" / "SCH" / "RAT") at its bottom.


// Function 1: startForm
// Purpose   : When the form is submitted, stay on the page, show a reference number
//             like "Submitted. Reference: PEN-123456", and stop a second submit.
// Called by : pension.html, scholarship.html, ration.html
// Gets      : prefix = "PEN", "SCH" or "RAT"

function startForm(prefix) {
    const form = document.getElementById("form");

    form.addEventListener("submit", function (event) {
        event.preventDefault();

        const number = Math.floor(100000 + Math.random() * 900000);
        document.getElementById("reference").innerText = "Submitted. Reference: " + prefix + "-" + number;
        document.getElementById("submit").disabled = true;
    });
}
