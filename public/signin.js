"use strict";
const form = document.getElementById("authForm");
const password = document.getElementById("authPassword");
const reveal = document.getElementById("showPassword");
const submit = document.getElementById("authSubmit");
const error = document.getElementById("authError");

reveal.onclick = () => {
  const show = password.type === "password";
  password.type = show ? "text" : "password";
  reveal.textContent = show ? "Hide" : "Show";
  reveal.setAttribute("aria-label", reveal.textContent + " password");
};

form.onsubmit = async event => {
  event.preventDefault();
  error.textContent = "";
  submit.disabled = true;
  submit.textContent = "Signing in…";
  try {
    const response = await fetch("/api/bridge?route=signin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(form)))
    });
    const result = await response.json();
    if (response.ok && result.ok) location.replace("/");
    else error.textContent = result.error || "Please try signing in again.";
  } catch {
    error.textContent = "Unable to reach SandhiTrack. Check your connection and try again.";
  } finally {
    submit.disabled = false;
    submit.textContent = "Sign in";
  }
};
