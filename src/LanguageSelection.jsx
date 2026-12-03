import React from "react";

function LanguageSelection({ onSelect }) {
  return (
    <div>
      <h1>AI Agent</h1>
      <h2>Select Your Language / ಭಾಷೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ / भाषा चुनें</h2>

      <button onClick={() => onSelect("English")}>English</button>
      <button onClick={() => onSelect("Kannada")}>ಕನ್ನಡ</button>
      <button onClick={() => onSelect("Hindi")}>हिन्दी</button>
    </div>
  );
}

export default LanguageSelection;