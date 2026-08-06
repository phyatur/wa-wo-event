"use strict";

/*
 * Wá wo event frontend
 *
 * This file connects the visible interface to the AWS API.
 * It handles:
 * 1. Listing events
 * 2. Creating registrations
 * 3. Finding registrations
 * 4. Cancelling registrations
 */

const config = window.APP_CONFIG || {};
const API_URL = (config.API_URL || "").replace(/\/$/, "");

const elements = {
  eventsGrid: document.getElementById("events-grid"),
  eventsStatus: document.getElementById("events-status"),
  refreshEvents: document.getElementById("refresh-events"),
  eventSelect: document.getElementById("event-select"),

  registrationForm: document.getElementById("registration-form"),
  registrationFeedback: document.getElementById("registration-feedback"),

  lookupForm: document.getElementById("lookup-form"),
  lookupEmail: document.getElementById("lookup-email"),
  registrationsStatus: document.getElementById("registrations-status"),
  registrationsList: document.getElementById("registrations-list"),
};

const applicationState = {
  events: [],
  eventsById: new Map(),
  currentLookupEmail: "",
};

/*
 * Displays a message to the user.
 *
 * The data-state attribute allows CSS to display success and
 * error messages using different colours.
 */
function setMessage(element, message, state = "") {
  element.textContent = message;

  if (state) {
    element.dataset.state = state;
  } else {
    delete element.dataset.state;
  }
}

/*
 * Converts an AWS API error response into readable text.
 */
function getErrorMessage(payload, fallbackMessage) {
  if (!payload) {
    return fallbackMessage;
  }

  if (typeof payload.message === "string") {
    return payload.message;
  }

  if (typeof payload.error === "string") {
    return payload.error;
  }

  if (payload.errors && typeof payload.errors === "object") {
    return Object.values(payload.errors).join(" ");
  }

  return fallbackMessage;
}

/*
 * Sends an HTTP request to API Gateway.
 */
async function apiRequest(path, options = {}) {
  if (!API_URL) {
    throw new Error("The frontend API URL has not been configured yet.");
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      Accept: "application/json",
      ...options.headers,
    },
  });

  let payload = {};

  try {
    payload = await response.json();
  } catch {
    payload = {};
  }

  if (!response.ok) {
    throw new Error(
      getErrorMessage(
        payload,
        `The request failed with status ${response.status}.`,
      ),
    );
  }

  return payload;
}

/*
 * Safely formats an event date.
 */
function formatDate(value) {
  if (!value) {
    return "Date to be announced";
  }

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

/*
 * Supports several possible event title field names.
 */
function getEventTitle(event) {
  return event.title || event.name || event.eventName || "Untitled event";
}

function getEventLocation(event) {
  return event.location || event.venue || "Location to be announced";
}

/*
 * Creates one event card using DOM elements.
 *
 * textContent is used instead of innerHTML. This prevents event
 * data from being interpreted as unsafe HTML.
 */
function createEventCard(event, index) {
  const card = document.createElement("article");
  card.className = "event-card";

  const number = document.createElement("span");
  number.className = "event-number";
  number.textContent = String(index + 1).padStart(2, "0");

  const details = document.createElement("div");

  const title = document.createElement("h3");
  title.textContent = getEventTitle(event);

  const date = document.createElement("p");
  date.className = "event-meta";
  date.textContent = formatDate(event.date || event.eventDate);

  const location = document.createElement("p");
  location.className = "event-meta";
  location.textContent = getEventLocation(event);

  const registerButton = document.createElement("button");
  registerButton.className = "button button-primary";
  registerButton.type = "button";
  registerButton.textContent = "Register";

  if (!event.eventId) {
    registerButton.disabled = true;
  }

  registerButton.addEventListener("click", () => {
    elements.eventSelect.value = event.eventId;
    document.getElementById("register").scrollIntoView({ behavior: "smooth" });
  });

  details.append(title, date, location);
  card.append(number, details, registerButton);

  return card;
}

/*
 * Adds the events to the page.
 */
function renderEvents(events) {
  elements.eventsGrid.replaceChildren();

  if (events.length === 0) {
    setMessage(
      elements.eventsStatus,
      "No upcoming events are currently available.",
    );

    return;
  }

  const fragment = document.createDocumentFragment();

  events.forEach((event, index) => {
    fragment.append(createEventCard(event, index));
  });

  elements.eventsGrid.append(fragment);

  setMessage(
    elements.eventsStatus,
    `${events.length} upcoming ${
      events.length === 1 ? "event" : "events"
    } found.`,
    "success",
  );
}

/*
 * Populates the event dropdown in the registration form.
 */
function populateEventSelect(events) {
  const selectedValue = elements.eventSelect.value;

  elements.eventSelect.replaceChildren();

  const defaultOption = document.createElement("option");
  defaultOption.value = "";
  defaultOption.textContent = "Choose an event";

  elements.eventSelect.append(defaultOption);

  events.forEach((event) => {
    if (!event.eventId) {
      return;
    }

    const option = document.createElement("option");
    option.value = event.eventId;
    option.textContent = `${getEventTitle(event)} — ${formatDate(
      event.date || event.eventDate,
    )}`;

    elements.eventSelect.append(option);
  });

  if (applicationState.eventsById.has(selectedValue)) {
    elements.eventSelect.value = selectedValue;
  }
}

/*
 * GET /events
 */
async function loadEvents() {
  setMessage(elements.eventsStatus, "Loading events…");
  elements.refreshEvents.disabled = true;

  try {
    const payload = await apiRequest("/events");

    const events = Array.isArray(payload) ? payload : payload.events || [];

    applicationState.events = events;
    applicationState.eventsById = new Map(
      events
        .filter((event) => event.eventId)
        .map((event) => [event.eventId, event]),
    );

    renderEvents(events);
    populateEventSelect(events);
  } catch (error) {
    elements.eventsGrid.replaceChildren();

    setMessage(elements.eventsStatus, error.message, "error");
  } finally {
    elements.refreshEvents.disabled = false;
  }
}

/*
 * POST /register
 */
async function submitRegistration(event) {
  event.preventDefault();

  const formData = new FormData(elements.registrationForm);

  const registration = {
    eventId: formData.get("eventId").trim(),
    name: formData.get("name").trim(),
    email: formData.get("email").trim().toLowerCase(),
  };

  const submitButton = elements.registrationForm.querySelector(
    'button[type="submit"]',
  );

  submitButton.disabled = true;

  setMessage(elements.registrationFeedback, "Creating your registration…");

  try {
    const payload = await apiRequest("/register", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(registration),
    });

    setMessage(
      elements.registrationFeedback,
      payload.message || "Your registration was successful.",
      "success",
    );

    elements.registrationForm.reset();
  } catch (error) {
    setMessage(elements.registrationFeedback, error.message, "error");
  } finally {
    submitButton.disabled = false;
  }
}

/*
 * Creates one registration card.
 */
function createRegistrationCard(registration) {
  const card = document.createElement("article");
  card.className = "registration-card";

  const matchingEvent = applicationState.eventsById.get(registration.eventId);

  const title = document.createElement("h3");
  title.textContent = matchingEvent
    ? getEventTitle(matchingEvent)
    : registration.eventName || "Event registration";

  const name = document.createElement("p");
  name.textContent = `Name: ${registration.name || "Not provided"}`;

  const email = document.createElement("p");
  email.textContent = `Email: ${registration.email || "Not provided"}`;

  const date = document.createElement("p");
  date.textContent = `Registered: ${formatDate(
    registration.registeredAt || registration.createdAt,
  )}`;

  const cancelButton = document.createElement("button");
  cancelButton.className = "button button-dark";
  cancelButton.type = "button";
  cancelButton.textContent = "Cancel registration";

  if (!registration.registrationId) {
    cancelButton.disabled = true;
  }

  cancelButton.addEventListener("click", () => {
    cancelRegistration(registration.registrationId);
  });

  card.append(title, name, email, date, cancelButton);

  return card;
}

/*
 * Displays registration results.
 */
function renderRegistrations(registrations) {
  elements.registrationsList.replaceChildren();

  if (registrations.length === 0) {
    setMessage(
      elements.registrationsStatus,
      "No registrations were found for this email.",
    );

    return;
  }

  const fragment = document.createDocumentFragment();

  registrations.forEach((registration) => {
    fragment.append(createRegistrationCard(registration));
  });

  elements.registrationsList.append(fragment);

  setMessage(
    elements.registrationsStatus,
    `${registrations.length} ${
      registrations.length === 1 ? "registration" : "registrations"
    } found.`,
    "success",
  );
}

/*
 * GET /registrations/{email}
 */
async function retrieveRegistrations(email) {
  setMessage(elements.registrationsStatus, "Finding your registrations…");

  elements.registrationsList.replaceChildren();

  try {
    const payload = await apiRequest(
      `/registrations/${encodeURIComponent(email)}`,
    );

    const registrations = Array.isArray(payload)
      ? payload
      : payload.registrations || [];

    renderRegistrations(registrations);
  } catch (error) {
    setMessage(elements.registrationsStatus, error.message, "error");
  }
}

async function submitRegistrationLookup(event) {
  event.preventDefault();

  const email = elements.lookupEmail.value.trim().toLowerCase();

  applicationState.currentLookupEmail = email;

  await retrieveRegistrations(email);
}

/*
 * DELETE /registration/{id}
 */
async function cancelRegistration(registrationId) {
  const confirmed = window.confirm(
    "Are you sure you want to cancel this registration?",
  );

  if (!confirmed) {
    return;
  }

  setMessage(elements.registrationsStatus, "Cancelling registration…");

  try {
    const payload = await apiRequest(
      `/registration/${encodeURIComponent(registrationId)}`,
      {
        method: "DELETE",
      },
    );

    setMessage(
      elements.registrationsStatus,
      payload.message || "Registration cancelled.",
      "success",
    );

    if (applicationState.currentLookupEmail) {
      await retrieveRegistrations(applicationState.currentLookupEmail);
    }
  } catch (error) {
    setMessage(elements.registrationsStatus, error.message, "error");
  }
}

/*
 * Connect interface actions after the page has loaded.
 */
elements.refreshEvents.addEventListener("click", loadEvents);

elements.registrationForm.addEventListener("submit", submitRegistration);

elements.lookupForm.addEventListener("submit", submitRegistrationLookup);

loadEvents();
