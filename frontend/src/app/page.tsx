
"use client";

import { FormEvent, useState } from "react";
import ReactMarkdown from "react-markdown";

type Message = { role: "user" | "assistant"; content: string };

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

function getSuggestions(content: string): string[] {
  const text = content.replace(/\\\*/g, "*");

  // Delivery location suggestions
  if (/delivery address|update your address|location need to be updated/i.test(text)) {
    return ["Update delivery location", "Show my cart"];
  }

  // Vegetarian alternatives suggested by Twiggy
  if (/vegetarian diet restriction|non-vegetarian.*cannot be added/i.test(text)) {
    const alternatives = text.match(
      /vegetarian options? like\s+(.+?)(?:\s+instead|\?|\.|$)/i
    );

    if (alternatives) {
      const dishes = [...alternatives[1].matchAll(/\*\*([^*]+)\*\*/g)]
        .map((match) => match[1].trim())
        .filter(Boolean);

      if (dishes.length > 0) {
        return [
          ...dishes.map((dish) => `Add ${dish} to cart`),
          "Show my cart",
        ];
      }
    }

    return ["Show vegetarian menu", "Show my cart"];
  }

  // Menu suggestions
  if (/here is the menu|menu for|available dishes/i.test(text)) {
    const dishes = [
      ...text.matchAll(/^[ \t]*[-*][ \t]+\*\*(.+?)\*\*([^\n]*)/gm),
    ]
      .filter((match) => {
        const fullDish = `${match[1]} ${match[2]}`;
        return !/\b(non-veg|nonvegetarian|chicken|mutton|fish|prawn|seafood)\b/i.test(fullDish);
      })
      .map((match) => match[1].trim())
      .filter(Boolean);

    return [
      ...dishes.slice(0, 4).map((dish) => `Add ${dish} to cart`),
      "Show my cart",
    ];
  }

  // Restaurant suggestions
  if (/restaurants in|restaurants available|restaurant options|found several restaurants|vegetarian-friendly restaurants/i.test(text)) {
    const restaurants = [
      ...text.matchAll(/^[ \t]*\d+\.[ \t]+\*\*(.+?)\*\*/gm),
    ]
      .map((match) => match[1].trim())
      .filter(Boolean);

    return [
      ...restaurants.slice(0, 4).map((name) => `Show menu of ${name}`),
      "Show my cart",
    ];
  }

  return ["Find restaurants", "Show my cart"];
}

export default function Home() {
  const [city, setCity] = useState("Mumbai");
  const [diet, setDiet] = useState("veg");
  const [allergens, setAllergens] = useState("");
  const [budget, setBudget] = useState("500");
  const [token, setToken] = useState("");
  const [authMode, setAuthMode] = useState<"signup" | "login" | "demo">("signup");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [conversationId, setConversationId] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [address, setAddress] = useState("Demo delivery location, Gateway of India, Mumbai");
  const [latitude, setLatitude] = useState("18.9220");
  const [longitude, setLongitude] = useState("72.8347");
  const [savingLocation, setSavingLocation] = useState(false);
  const [locationStatus, setLocationStatus] = useState("");

  async function authenticate(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const isSignup = authMode === "signup";
      const response = await fetch(
        `${API_URL}/api/auth/${isSignup ? "signup" : "login"}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(
            isSignup
              ? {
                  full_name: fullName,
                  email,
                  password,
                  city,
                  diet,
                  allergens: allergens.split(",").map((a) => a.trim()).filter(Boolean),
                  budget: Number(budget),
                }
              : { email, password }
          ),
        }
      );

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Authentication failed.");
      }

      setToken(data.token);
      setCity(data.user.city);
      setDiet(data.user.diet);
      setAllergens((data.user.allergens || []).join(", "));
      setBudget(String(data.user.budget));
      setFullName(data.user.full_name);
      setConversationId(crypto.randomUUID());
      setMessages([{
        role: "assistant",
        content: `Welcome${data.user.full_name ? `, ${data.user.full_name}` : ""} to Twiggy Genie! Your ${data.user.diet} food preferences are ready. What would you like to eat today?`,
      }]);
      sessionStorage.setItem("twiggy_token", data.token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function startSession(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/eval/token`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          city,
          diet,
          allergens: allergens.split(",").map((a) => a.trim()).filter(Boolean),
          budget: Number(budget),
        }),
      });

      if (!response.ok) {
        throw new Error("Could not create your session. Check your details and backend.");
      }

      const data = await response.json();
      setToken(data.token);
      setConversationId(crypto.randomUUID());
      setMessages([
        {
          role: "assistant",
          content: `Welcome to Twiggy Genie! Your ${diet} food preferences are ready. I'm here to help you discover restaurants, explore menus, build your cart and place orders. What would you like to eat today?`,
        },
      ]);
      sessionStorage.setItem("twiggy_token", data.token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function sendMessage(e: FormEvent) {
    e.preventDefault();
    const message = input.trim();
    if (!message || !token || loading) return;

    setInput("");
    setError("");
    setMessages((prev) => [...prev, { role: "user", content: message }]);
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ message, conversation_id: conversationId }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Assistant is temporarily unavailable.");
      }

      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Message failed. Please retry.");
    } finally {
      setLoading(false);
    }
  }

  async function saveLocation(e: FormEvent) {
    e.preventDefault();
    if (!token || savingLocation) return;

    setSavingLocation(true);
    setLocationStatus("");
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/profile/location`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          address,
          latitude: Number(latitude),
          longitude: Number(longitude),
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "Could not save delivery location.");
      }

      setLocationStatus("Delivery location saved successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Location update failed.");
    } finally {
      setSavingLocation(false);
    }
  }

  function resetSession() {
    sessionStorage.removeItem("twiggy_token");
    setToken("");
    setMessages([]);
    setConversationId("");
    setError("");
  }

  return (
    <main className="flex h-dvh flex-col overflow-hidden bg-[#faf9f6] text-[#20251f]">
      <header className="border-b border-[#e9e7df] bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#245c3b] text-xl text-white">✳</div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">twiggy genie</h1>
              <p className="text-xs text-[#777d73]">Your AI food ordering assistant</p>
            </div>
          </div>
          <span className="rounded-full bg-[#edf5ed] px-3 py-1.5 text-xs font-semibold text-[#245c3b]">
            ● AI-powered food discovery
          </span>
        </div>
      </header>

      <div className="mx-auto grid w-full min-h-0 max-w-6xl flex-1 grid-cols-1 gap-6 overflow-hidden px-5 py-4 md:grid-cols-[320px_minmax(0,1fr)]">
        <aside className="min-h-0 overflow-y-auto rounded-3xl border border-[#e9e7df] bg-white p-6 shadow-sm">
          <div className="mb-5">
            <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#7c846f]">Your preferences</p>
            <h2 className="mt-2 text-xl font-bold">Let's get your food right.</h2>
            <p className="mt-2 text-sm leading-6 text-[#777d73]">Set your preferences to start a personalized food ordering session.</p>
          </div>

          {authMode !== "demo" && !token && (
            <form onSubmit={authenticate} className="mb-6 space-y-4">
              <div className="grid grid-cols-2 rounded-xl bg-[#f3f5ee] p-1">
                <button type="button" onClick={() => setAuthMode("signup")}
                  className={`rounded-lg py-2 text-sm font-semibold ${authMode === "signup" ? "bg-white text-[#245c3b] shadow-sm" : "text-[#777d73]"}`}>
                  Sign up
                </button>
                <button type="button" onClick={() => setAuthMode("login")}
                  className={`rounded-lg py-2 text-sm font-semibold ${authMode === "login" ? "bg-white text-[#245c3b] shadow-sm" : "text-[#777d73]"}`}>
                  Log in
                </button>
              </div>

              {authMode === "signup" && (
                <label className="block text-sm font-semibold">
                  Full name
                  <input value={fullName} onChange={(e) => setFullName(e.target.value)} required maxLength={160}
                    className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
                </label>
              )}

              <label className="block text-sm font-semibold">
                Email
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required maxLength={255}
                  className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
              </label>

              <label className="block text-sm font-semibold">
                Password
                <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={authMode === "signup" ? 8 : 1} maxLength={128}
                  className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
                {authMode === "signup" && <span className="mt-1 block text-xs font-normal text-[#898d84]">At least 8 characters.</span>}
              </label>

              {authMode === "signup" && (
                <>
                  <label className="block text-sm font-semibold">
                    Delivery city
                    <input value={city} onChange={(e) => setCity(e.target.value)} required maxLength={80}
                      className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
                  </label>

                  <label className="block text-sm font-semibold">
                    Food preference
                    <select value={diet} onChange={(e) => setDiet(e.target.value)}
                      className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]">
                      <option value="veg">Vegetarian</option>
                      <option value="jain">Jain</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="nonveg">Non-vegetarian</option>
                    </select>
                  </label>

                  <label className="block text-sm font-semibold">
                    Allergens to avoid
                    <input value={allergens} onChange={(e) => setAllergens(e.target.value)} placeholder="e.g. peanuts, dairy"
                      className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
                  </label>

                  <label className="block text-sm font-semibold">
                    Default budget (₹)
                    <input type="number" min="1" step="1" required value={budget} onChange={(e) => setBudget(e.target.value)}
                      className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
                  </label>
                </>
              )}

              <button type="submit" disabled={loading}
                className="w-full rounded-xl bg-[#245c3b] px-4 py-3 font-semibold text-white transition hover:bg-[#19472d] disabled:opacity-50">
                {loading ? "Please wait..." : authMode === "signup" ? "Create account →" : "Log in →"}
              </button>

              <button type="button" onClick={() => setAuthMode("demo")}
                className="w-full text-xs font-medium text-[#777d73] underline">
                Continue with demo instead
              </button>
            </form>
          )}

          {authMode === "demo" && !token && (
            <button type="button" onClick={() => setAuthMode("signup")}
              className="mb-4 text-sm font-semibold text-[#245c3b] underline">
              Back to sign up / log in
            </button>
          )}

          {authMode === "demo" && (
          <form onSubmit={startSession} className="space-y-4">
            <label className="block text-sm font-semibold">
              Delivery city
              <input value={city} onChange={(e) => setCity(e.target.value)} required maxLength={80}
                className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
            </label>

            <label className="block text-sm font-semibold">
              Food preference
              <select value={diet} onChange={(e) => setDiet(e.target.value)}
                className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]">
                <option value="veg">Vegetarian</option>
                <option value="jain">Jain</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="nonveg">Non-vegetarian</option>
              </select>
            </label>

            <label className="block text-sm font-semibold">
              Allergens to avoid
              <input value={allergens} onChange={(e) => setAllergens(e.target.value)}
                placeholder="e.g. peanuts, dairy"
                className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
              <span className="mt-1 block text-xs font-normal text-[#898d84]">Separate multiple allergens with commas.</span>
            </label>

            <label className="block text-sm font-semibold">
              Budget (₹)
              <input type="number" min="1" step="1" required value={budget} onChange={(e) => setBudget(e.target.value)}
                className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 font-normal outline-none focus:border-[#39744b]" />
            </label>

            <button disabled={loading} className="w-full rounded-xl bg-[#245c3b] px-4 py-3 font-semibold text-white transition hover:bg-[#19472d] disabled:opacity-50">
              {loading && !token ? "Starting..." : token ? "Update preferences" : "Start ordering →"}
            </button>
          </form>
          )}

          {token && (
            <form onSubmit={saveLocation} className="mt-6 space-y-3 border-t border-[#eeeee8] pt-5">
              <div>
                <p className="text-xs font-bold uppercase tracking-[0.16em] text-[#7c846f]">Delivery location</p>
                <p className="mt-1 text-xs leading-5 text-[#898d84]">Demo location for order preview and ETA testing.</p>
              </div>

              <label className="block text-sm font-semibold">
                Address
                <input value={address} onChange={(e) => setAddress(e.target.value)} required minLength={5} maxLength={500}
                  className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 text-sm font-normal outline-none focus:border-[#39744b]" />
              </label>

              <div className="grid grid-cols-2 gap-3">
                <label className="block text-sm font-semibold">
                  Latitude
                  <input type="number" step="any" min="-90" max="90" required value={latitude} onChange={(e) => setLatitude(e.target.value)}
                    className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 text-sm font-normal outline-none focus:border-[#39744b]" />
                </label>
                <label className="block text-sm font-semibold">
                  Longitude
                  <input type="number" step="any" min="-180" max="180" required value={longitude} onChange={(e) => setLongitude(e.target.value)}
                    className="mt-2 w-full rounded-xl border border-[#e5e5dc] bg-[#fafaf7] px-3 py-3 text-sm font-normal outline-none focus:border-[#39744b]" />
                </label>
              </div>

              <button type="submit" disabled={savingLocation}
                className="w-full rounded-xl border border-[#245c3b] px-4 py-3 text-sm font-semibold text-[#245c3b] hover:bg-[#edf5ed] disabled:opacity-50">
                {savingLocation ? "Saving..." : "Save delivery location"}
              </button>

              {locationStatus && <p className="text-xs text-[#245c3b]">{locationStatus}</p>}
            </form>
          )}

          {token && (
            <button onClick={resetSession} className="mt-3 w-full rounded-xl border border-[#e5e5dc] px-4 py-2.5 text-sm font-medium text-[#666d61] hover:bg-[#fafaf7]">
              End session
            </button>
          )}

          <div className="mt-6 rounded-2xl bg-[#f3f5ee] p-4">
            <p className="text-sm font-semibold text-[#315b3a]">Your food, your rules.</p>
            <p className="mt-1 text-xs leading-5 text-[#747d6c]">Dietary preferences and allergen restrictions guide your food discovery.</p>
          </div>
        </aside>

        <section className="flex min-h-0 min-w-0 flex-col overflow-hidden rounded-3xl border border-[#e9e7df] bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-[#eeeee8] px-5 py-4">
            <div>
              <h2 className="font-bold">Your food assistant</h2>
              <p className="mt-1 text-xs text-[#858a80]">{token ? "Session active · Ready to chat" : "Set your preferences to begin"}</p>
            </div>
            <div className="flex items-center gap-2 text-xs text-[#54805b]">
              <span className="h-2 w-2 rounded-full bg-[#55a66b]"></span> {token ? "Connected" : "Waiting"}
            </div>
          </div>

          <div className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto overscroll-contain bg-[#fdfdfb] p-5">
            {!token && messages.length === 0 && (
              <div className="m-auto max-w-sm py-12 text-center">
                <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-3xl bg-[#edf4e9] text-3xl">🥗</div>
                <h3 className="mt-5 text-xl font-bold">Hungry? Let's fix that.</h3>
                <p className="mt-2 text-sm leading-6 text-[#82867e]">Tell Twiggy Genie what you're craving. Discover restaurants, explore menus and order food through a natural conversation.</p>
                <div className="mt-5 flex flex-wrap justify-center gap-2">
                  {["Find restaurants", "Explore menus", "Track my order"].map((item) => (
                    <span key={item} className="rounded-full border border-[#e9e9df] bg-white px-3 py-2 text-xs text-[#687362]">{item}</span>
                  ))}
                </div>
              </div>
            )}

            {messages.map((msg, index) => (
              <div
                key={index}
                className={`flex w-full ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div className={`max-w-[88%] rounded-2xl px-5 py-3.5 text-sm leading-7 shadow-sm ${
                  msg.role === "user"
                    ? "rounded-br-md bg-[#245c3b] text-white shadow-[#245c3b]/10"
                    : "rounded-bl-md border border-[#e8ebe3] bg-white text-[#303a30]"
                }`}>
                  {msg.role === "assistant" && (
                    <p className="mb-1 text-[10px] font-bold uppercase tracking-[0.14em] text-[#54805b]">
                      Twiggy Genie
                    </p>
                  )}
                  <ReactMarkdown
                    components={{
                      strong: ({ children }) => (
                        <strong className="font-bold text-[#245c3b]">{children}</strong>
                      ),
                      p: ({ children }) => (
                        <p className="mb-2 last:mb-0">{children}</p>
                      ),
                      ol: ({ children }) => (
                        <ol className="mb-2 list-decimal space-y-1 pl-5">{children}</ol>
                      ),
                      ul: ({ children }) => (
                        <ul className="mb-2 list-disc space-y-1 pl-5">{children}</ul>
                      ),
                      li: ({ children }) => <li>{children}</li>,
                    }}
                  >
                    {msg.content.replace(/\\\*/g, "*")}
                  </ReactMarkdown>
                </div>
              </div>
            ))}

            {token && messages.length > 0 && messages[messages.length - 1].role === "assistant" && !loading && (
              <div className="mb-2 space-y-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-[#858a80]">
                  Suggested next steps
                </p>
                <div className="flex flex-wrap gap-2">
                  {getSuggestions(messages[messages.length - 1].content).map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => setInput(prompt)}
                      className="rounded-full border border-[#dfe8dc] bg-white px-3 py-2 text-xs font-medium text-[#315b3a] transition hover:border-[#245c3b] hover:bg-[#edf5ed]"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {loading && token && (
              <div className="flex justify-start">
                <div className="flex items-center gap-3 rounded-2xl rounded-bl-md border border-[#ecece4] bg-white px-4 py-4">
                  <span className="text-sm font-medium text-[#667365]">
                    Twiggy is thinking
                  </span>
                  <span className="flex gap-1">
                    <span className="h-2 w-2 animate-bounce rounded-full bg-[#245c3b]" />
                    <span className="h-2 w-2 animate-bounce rounded-full bg-[#245c3b] [animation-delay:150ms]" />
                    <span className="h-2 w-2 animate-bounce rounded-full bg-[#245c3b] [animation-delay:300ms]" />
                  </span>
                </div>
              </div>
            )}
          </div>

          {error && <p role="alert" className="mx-5 mb-2 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

          <form onSubmit={sendMessage} className="border-t border-[#eeeee8] bg-white p-4">
            <div className="flex items-center gap-3 rounded-2xl border border-[#e5e5dc] bg-[#fafaf7] p-2 focus-within:border-[#39744b]">
              <input value={input} onChange={(e) => setInput(e.target.value)}
                disabled={!token || loading} placeholder={token ? "What are you craving today?" : "Start your session first..."}
                className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm outline-none disabled:cursor-not-allowed" />
              <button type="submit" disabled={!token || loading || !input.trim()}
                className="rounded-xl bg-[#245c3b] px-5 py-3 text-sm font-semibold text-white hover:bg-[#19472d] disabled:cursor-not-allowed disabled:opacity-40">
                Send ↑
              </button>
            </div>
            <p className="mt-3 text-center text-[11px] text-[#999d94]">Review your order details carefully before confirming a purchase.</p>
          </form>
        </section>
      </div>

      <footer className="mx-auto max-w-6xl px-5 pb-8 text-center text-xs text-[#999d94]">
        Twiggy Genie · Food ordering through conversational AI and MCP
      </footer>
    </main>
  );
}
