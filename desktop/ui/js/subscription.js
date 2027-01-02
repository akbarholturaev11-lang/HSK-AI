const PLAN_ORDER = ["hsk30_unlock", "1_month", "3_months", "10_days"];
const METHOD_ORDER = ["visa", "alipay", "wechat"];
const SCREENSHOT_TYPES = new Set([
  "image/jpeg",
  "image/jpg",
  "image/png",
  "image/webp",
]);
const MAX_SCREENSHOT_BYTES = 8 * 1024 * 1024;

function node(tag, className = "", text = "") {
  const value = document.createElement(tag);
  if (className) value.className = className;
  if (text !== "") value.textContent = String(text);
  return value;
}

function normalizedDate(value, language) {
  if (!value) return "";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return "";
  const locale = language === "ru" ? "ru-RU" : language === "tj" ? "tg-TJ" : "uz-UZ";
  return new Intl.DateTimeFormat(locale, {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(parsed);
}

function safeQrSource(value) {
  const source = String(value || "");
  return /^data:image\/(?:jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(source)
    ? source
    : "";
}

function availableMethods(overview) {
  const prices = overview?.prices || {};
  return METHOD_ORDER.filter(
    (method) => Object.keys(prices[method] || {}).length > 0,
  );
}

function availablePlans(overview, method) {
  const prices = overview?.prices?.[method] || {};
  return PLAN_ORDER.filter((plan) => prices[plan]);
}

function fileDataUrl(file) {
  if (!file || !SCREENSHOT_TYPES.has(String(file.type || "").toLowerCase())) {
    return Promise.reject(new Error("desktop_payment_file_type_invalid"));
  }
  if (!Number.isFinite(file.size) || file.size <= 0 || file.size > MAX_SCREENSHOT_BYTES) {
    return Promise.reject(new Error("desktop_payment_file_too_large"));
  }
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("desktop_payment_file_read_failed"));
    reader.readAsDataURL(file);
  });
}

// Course access also includes trials and bonuses. Only confirmed billing state
// can be compared to an actual subscription result.
function billingPaid(user) {
  const state = String(user?.access_state || "").toLowerCase();
  return state ? ["paid", "pro_active"].includes(state) : Boolean(user?.is_paid);
}

export class DesktopSubscriptionController {
  constructor({
    host,
    bridge,
    t,
    language,
    onSessionExpired,
    onAccessChanged,
    onToast,
  }) {
    this.host = host;
    this.bridge = bridge;
    this.t = t;
    this.language = language;
    this.onSessionExpired = onSessionExpired;
    this.onAccessChanged = onAccessChanged;
    this.onToast = onToast;
    this.user = null;
    this.overview = null;
    this.mode = "subscription";
    this.plan = "1_month";
    this.method = "visa";
    this.country = "tj";
    this.quote = null;
    this.screenshotDataUrl = "";
    this.screenshotName = "";
    this.loading = false;
    this.quoting = false;
    this.submitting = false;
    this.errorCode = "";
    this.sessionGeneration = 0;
    this.contextGeneration = 0;
    this.selectionGeneration = 0;
    this.screenshotGeneration = 0;
    this.overviewFresh = false;
    this.overviewRequest = null;
    this.submitRequest = null;
    this.entered = false;
    this.lastUserPaid = false;
  }

  setLanguage(language) {
    this.language = language;
    if (this.host?.isConnected) this.render();
  }

  // Bootstrapping and logout are explicit session boundaries. The native
  // bridge does not expose a canonical user ID to this webview; names are not IDs.
  setUser(user, { newSession = false } = {}) {
    if (newSession || Boolean(user) !== Boolean(this.user)) {
      this.sessionGeneration++;
      this.submitRequest = null;
      this.submitting = false;
      this.entered = false;
      this.mode = "subscription";
      this.plan = "1_month";
      this.method = "visa";
      this.country = "tj";
      this.invalidateContext();
      this.host?.replaceChildren();
    } else if (user && billingPaid(user) !== this.lastUserPaid &&
        this.overview && billingPaid(user) !== Boolean(this.overview.access?.is_paid) && !this.submitting) {
      // The lightweight account sync found a real entitlement change elsewhere.
      this.invalidateContext();
    }
    this.user = user || null;
    this.lastUserPaid = billingPaid(user);
  }

  deactivate() {
    this.entered = false;
    this.host = null;
  }

  invalidateContext() {
    this.contextGeneration++;
    this.overviewRequest = null;
    this.overview = null;
    this.overviewFresh = false;
    this.loading = false;
    this.resetCheckout();
  }

  resetCheckout() {
    this.selectionGeneration++;
    this.screenshotGeneration++;
    this.quoting = false;
    this.quote = null;
    this.screenshotDataUrl = "";
    this.screenshotName = "";
    this.errorCode = "";
  }

  ensureSelection() {
    const methods = availableMethods(this.overview);
    if (!methods.includes(this.method)) this.method = methods[0] || "visa";
    const plans = availablePlans(this.overview, this.method);
    if (!plans.includes(this.plan)) this.plan = plans[0] || "1_month";
  }

  canCheckout() {
    return Boolean(
      this.user && this.overviewFresh && !this.loading && this.overview &&
      !this.overview?.access?.is_paid && this.overview?.access?.state !== "blocked" &&
      !this.overview.pending_payment && this.overview.checkout_allowed !== false &&
      !this.overview.read_only_reason &&
      availablePlans(this.overview, this.method).includes(this.plan)
    );
  }

  async open({ refresh = false, mode = "subscription" } = {}) {
    const nextMode = mode === "hsk30_unlock" ? "hsk30_unlock" : "subscription";
    const entering = !this.entered;
    this.entered = true;
    const modeChanged = this.mode !== nextMode;
    if (modeChanged) {
      this.mode = nextMode;
      this.plan = nextMode === "hsk30_unlock" ? "hsk30_unlock" : "1_month";
      this.invalidateContext();
    }
    if (this.user && !this.submitting && (entering || modeChanged || refresh || (!this.overview && !this.errorCode))) {
      await this.refresh();
    } else this.render();
  }

  async refresh() {
    if (!this.user || this.submitting) return;
    // Join one real opening for this session/mode. Rerender is not an entry.
    if (this.overviewRequest) {
      this.render();
      return this.overviewRequest.promise;
    }
    const request = { context: this.contextGeneration, mode: this.mode };
    this.overviewRequest = request;
    const current = () => this.overviewRequest === request && this.contextGeneration === request.context;
    const previousPaid = this.overview ? Boolean(this.overview.access?.is_paid) : billingPaid(this.user);
    this.overviewFresh = false;
    this.resetCheckout();
    this.loading = true;
    this.render();
    request.promise = (async () => {
      try {
        const result = await this.bridge.subscriptionOverview(request.mode);
        if (!current()) return;
        if (!result || result.ok !== true || !result.access || result.mode !== request.mode) {
          throw new Error("desktop_subscription_payload_invalid");
        }
        this.overview = result;
        this.overviewFresh = true;
        this.ensureSelection();
        if (Boolean(result.access.is_paid) !== previousPaid) {
          this.onAccessChanged?.(result.access);
        }
      } catch (error) {
        if (!current() || this.isSessionError(error)) return;
        this.overview = null;
        this.errorCode = error?.code || error?.message || "desktop_subscription_unavailable";
      } finally {
        if (current()) {
          this.overviewRequest = null;
          this.loading = false;
          this.render();
        }
      }
    })();
    return request.promise;
  }

  isSessionError(error) {
    if (typeof this.onSessionExpired !== "function") return false;
    return this.onSessionExpired(error) === true;
  }

  choosePlan(plan) {
    if (this.loading || this.submitting || plan === this.plan ||
        !availablePlans(this.overview, this.method).includes(plan)) return;
    this.plan = plan;
    this.resetCheckout();
    this.render();
  }

  chooseMethod(method) {
    if (this.loading || this.submitting || method === this.method ||
        !availableMethods(this.overview).includes(method)) return;
    this.method = method;
    this.ensureSelection();
    this.resetCheckout();
    this.render();
  }

  chooseCountry(country) {
    if (this.loading || this.submitting || this.method !== "visa" || country === this.country ||
        !["tj", "uz", "ru", "other"].includes(country)) return;
    this.country = country;
    this.resetCheckout();
    this.render();
  }

  async loadQuote() {
    if (this.quoting || this.submitting || !this.canCheckout()) return;
    this.resetCheckout();
    const context = this.contextGeneration, selection = this.selectionGeneration;
    const plan = this.plan, method = this.method, mode = this.mode;
    const country = method === "visa" ? this.country : null;
    const current = () => this.contextGeneration === context && this.selectionGeneration === selection;
    this.quoting = true;
    this.render();
    try {
      const result = await this.bridge.subscriptionQuote(plan, method, country);
      if (!current()) return;
      if (!result || result.ok !== true || !result.quote || result.mode !== mode ||
          result.quote.plan_type !== plan || result.quote.payment_method !== method ||
          (result.quote.card_country ?? null) !== country) {
        throw new Error("desktop_subscription_quote_invalid");
      }
      this.quote = result.quote;
    } catch (error) {
      if (!current() || this.isSessionError(error)) return;
      this.errorCode = error?.code || error?.message || "desktop_subscription_quote_failed";
    } finally {
      if (current()) {
        this.quoting = false;
        this.render();
      }
    }
  }

  async selectScreenshot(file) {
    if (!this.quote || this.submitting || !this.canCheckout()) return;
    const generation = ++this.screenshotGeneration;
    const quote = this.quote;
    const current = () => generation === this.screenshotGeneration && this.quote === quote;
    this.screenshotDataUrl = "";
    this.screenshotName = "";
    this.render();
    try {
      const data = await fileDataUrl(file);
      if (!current()) return;
      this.screenshotDataUrl = data;
      this.screenshotName = String(file.name || this.t("paymentScreenshot"));
      this.errorCode = "";
    } catch (error) {
      if (!current()) return;
      this.errorCode = error?.message || "desktop_payment_file_invalid";
    }
    this.render();
  }

  async submit() {
    if (this.submitting || this.quoting || !this.canCheckout() || !this.quote || !this.screenshotDataUrl) {
      if (!this.screenshotDataUrl && !this.submitting) this.onToast?.(this.t("paymentScreenshotRequired"));
      return;
    }
    const request = { session: this.sessionGeneration, context: this.contextGeneration, mode: this.mode };
    this.submitRequest = request;
    const current = () => request === this.submitRequest && request.session === this.sessionGeneration;
    const sameContext = () => current() && request.context === this.contextGeneration;
    this.submitting = true;
    this.errorCode = "";
    this.render();
    let submitted = false;
    try {
      const result = await this.bridge.subscriptionSubmit(
        this.plan,
        this.method,
        this.method === "visa" ? this.country : null,
        this.screenshotDataUrl,
        this.overview?.attempt_id || null,
      );
      if (!current()) return;
      if (!result || result.ok !== true || result.status !== "pending" || result.mode !== request.mode) {
        throw new Error("desktop_subscription_submit_invalid");
      }
      submitted = true;
      // Clear the receipt/quote and require verified payment state before
      // allowing any further action, even if the user switched product tabs.
      this.invalidateContext();
    } catch (error) {
      if (!current() || this.isSessionError(error)) return;
      if (sameContext()) this.errorCode = error?.code || error?.message || "desktop_subscription_submit_failed";
    } finally {
      if (current()) {
        this.submitRequest = null;
        this.submitting = false;
        if ((submitted || request.context !== this.contextGeneration) && this.entered) {
          await this.refresh();
        }
        if (submitted && request.session === this.sessionGeneration) this.onToast?.(this.t("paymentSent"));
        if (request.session === this.sessionGeneration) this.render();
      }
    }
  }

  render() {
    if (!this.host) return;
    this.host.replaceChildren();
    this.host.dataset.loading = String(this.loading || this.quoting || this.submitting);

    if ((this.loading || this.submitting) && !this.overview) {
      const loading = node("section", "subscription-state card-panel");
      loading.append(node("div", "spinner"), node("p", "", this.t("subscriptionLoading")));
      this.host.append(loading);
      return;
    }

    if (!this.overview) {
      this.host.append(this.renderErrorState());
      return;
    }

    const access = this.overview.access || {};
    if (access.state === "blocked") {
      const blocked = node("section", "subscription-state card-panel");
      blocked.append(
        node("p", "eyebrow", this.t("accountAccess")),
        node("h3", "", this.t("subscriptionBlockedTitle")),
        node("p", "muted", this.t("subscriptionBlockedBody")),
      );
      this.host.append(blocked);
      return;
    }

    if (access.is_paid) {
      this.host.append(this.renderPaid(access));
      return;
    }

    if (this.overview.pending_payment) {
      this.host.append(this.renderPending(this.overview.pending_payment));
      return;
    }

    if (this.overview.read_only_reason === "payment_telegram_required") {
      const unavailable = node("section", "subscription-state card-panel");
      unavailable.append(
        node("h3", "", this.t("accountAccess")),
        node("p", "muted", this.t("paymentTelegramRequired")),
      );
      this.host.append(unavailable);
      return;
    }

    this.ensureSelection();
    this.host.append(this.renderCheckout());
  }

  renderErrorState() {
    const wrap = node("section", "subscription-state card-panel");
    wrap.append(
      node("div", "subscription-state-mark", "!"),
      node("h3", "", this.t("subscriptionUnavailableTitle")),
      node("p", "muted", this.t("subscriptionUnavailableBody")),
    );
    const retry = node("button", "primary-button", this.t("retry"));
    retry.type = "button";
    retry.addEventListener("click", () => this.refresh());
    wrap.append(retry);
    return wrap;
  }

  renderPaid(access) {
    const card = node("section", "subscription-active card-panel");
    const seal = node("div", "subscription-seal", "✓");
    const copy = node("div", "subscription-active-copy");
    copy.append(
      node("p", "eyebrow", this.t("premiumAccess")),
      node("h3", "", this.t("subscriptionActiveTitle")),
      node(
        "p",
        "muted",
        access.expires_at
          ? this.t("subscriptionActiveUntil", {
              date: normalizedDate(access.expires_at, this.language),
            })
          : this.t("paidAccessDescription"),
      ),
      node("small", "subscription-renew-note", this.t("subscriptionRenewLocked")),
    );
    const refresh = node("button", "secondary-button", this.t("subscriptionRefresh"));
    refresh.type = "button";
    refresh.disabled = this.loading || this.submitting;
    refresh.addEventListener("click", () => this.refresh());
    card.append(seal, copy, refresh);
    return card;
  }

  renderPending(payment) {
    const card = node("section", "subscription-pending card-panel");
    card.append(
      node("div", "subscription-state-mark", "…"),
      node("p", "eyebrow", this.t("paymentReview")),
      node("h3", "", this.t("paymentPendingTitle")),
      node("p", "muted", this.t("paymentPendingBody")),
      node(
        "strong",
        "pending-payment-meta",
        `${this.t(`plan_${payment.plan_type}`)} · ${payment.amount || "—"} ${payment.currency || ""}`,
      ),
    );
    const refresh = node("button", "primary-button", this.t("subscriptionRefresh"));
    refresh.type = "button";
    refresh.disabled = this.loading || this.submitting;
    refresh.addEventListener("click", () => this.refresh());
    card.append(refresh);
    return card;
  }

  renderCheckout() {
    const shell = node("div", "subscription-layout subWrap");
    const chooser = node("section", "subscription-chooser subHead card-panel card");
    const hsk30Unlock = this.overview?.mode === "hsk30_unlock";
    chooser.append(
      node("p", "eyebrow", hsk30Unlock ? "HSK 3.0" : this.t("subscriptionChoosePlan")),
      node("h3", "", this.t(hsk30Unlock ? "hsk30UnlockTitle" : "subscriptionUnlockTitle")),
      node("p", "muted", this.t(hsk30Unlock ? "hsk30UnlockBody" : "subscriptionUnlockBody")),
    );

    const plans = node("div", "subscription-plans planGrid");
    availablePlans(this.overview, this.method).forEach((plan) => {
      const info = this.overview.prices?.[this.method]?.[plan] || {};
      const button = node("button", `subscription-plan plan${plan === "3_months" ? " featured" : ""}`);
      button.type = "button";
      button.dataset.testid = "subscription-plan";
      button.dataset.plan = plan;
      button.disabled = this.loading || this.submitting || !this.overviewFresh;
      button.classList.toggle("is-active", plan === this.plan);
      button.classList.toggle("current", plan === this.plan);
      if (plan === "hsk30_unlock") button.classList.add("featured");
      const price = node("div", "planPrice");
      price.append(
        node("b", "", info.final_amount ?? "—"),
        node("span", "", info.currency || ""),
      );
      const meta = node("div", "planMeta");
      meta.append(node("span", "subscription-plan-name planName", this.t(`plan_${plan}`)));
      if (plan === "3_months") {
        meta.append(node("span", "planTag", this.t("subscriptionBestValue")));
      }
      if (info.discount_applied) {
        meta.append(
          node("small", "subscription-discount planDiscount", `−${Number(info.discount_percent || 0)}%`),
        );
      }
      button.append(
        meta,
        price,
        node("div", "planNote", this.t("subscriptionPlanServerPrice")),
      );
      button.addEventListener("click", () => this.choosePlan(plan));
      plans.append(button);
    });
    chooser.append(plans);

    chooser.append(node("h4", "subscription-subtitle", this.t("paymentMethod")));
    const methods = node("div", "payment-methods");
    availableMethods(this.overview).forEach((method) => {
      const button = node("button", "payment-method");
      button.type = "button";
      button.dataset.testid = "payment-method";
      button.dataset.method = method;
      button.disabled = this.loading || this.submitting || !this.overviewFresh;
      button.classList.toggle("is-active", method === this.method);
      button.textContent = this.t(`method_${method}`);
      button.addEventListener("click", () => this.chooseMethod(method));
      methods.append(button);
    });
    chooser.append(methods);

    if (this.method === "visa") chooser.append(this.renderCountries());

    const quoteButton = node(
      "button",
      "primary-button subscription-quote-button",
      this.quoting ? this.t("subscriptionQuoteLoading") : this.t("subscriptionContinue"),
    );
    quoteButton.type = "button";
    quoteButton.disabled = this.quoting || this.submitting || !this.canCheckout();
    quoteButton.addEventListener("click", () => this.loadQuote());
    chooser.append(quoteButton);

    const payment = this.quote ? this.renderPayment() : this.renderCheckoutIntro();
    shell.append(chooser, payment);
    return shell;
  }

  renderCountries() {
    const wrap = node("div", "payment-countries");
    wrap.append(node("span", "subscription-field-label", this.t("cardCountry")));
    const choices = node("div", "payment-country-list");
    ["tj", "uz", "ru", "other"].forEach((country) => {
      const button = node("button", "payment-country", this.t(`country_${country}`));
      button.type = "button";
      button.classList.toggle("is-active", this.country === country);
      button.disabled = this.loading || this.submitting || !this.overviewFresh;
      button.addEventListener("click", () => this.chooseCountry(country));
      choices.append(button);
    });
    wrap.append(choices);
    return wrap;
  }

  renderCheckoutIntro() {
    const card = node("section", "subscription-preview card-panel card");
    card.append(
      node("div", "subscription-preview-glyph", "会"),
      node("p", "eyebrow", this.t("singleAccount")),
      node("h3", "", this.t("subscriptionPreviewTitle")),
      node("p", "muted", this.t("subscriptionPreviewBody")),
    );
    const benefits = node("ul", "subscription-benefits");
    ["subscriptionBenefitCourse", "subscriptionBenefitProgress", "subscriptionBenefitDesktop"].forEach(
      (key) => benefits.append(node("li", "", this.t(key))),
    );
    card.append(benefits);
    if (this.errorCode) card.append(node("p", "form-error", this.t(this.errorCode)));
    return card;
  }

  renderPayment() {
    const quote = this.quote || {};
    const card = node("section", "subscription-payment card-panel");
    card.append(
      node("p", "eyebrow", this.t("paymentInstructions")),
      node("h3", "", this.t("paymentAmountTitle")),
    );
    const amount = node("div", "payment-amount");
    amount.append(
      node("strong", "", quote.pay_amount || quote.final_amount || "—"),
      node("span", "", quote.pay_currency || quote.final_currency || ""),
    );
    card.append(amount);
    if (quote.discount_applied) {
      card.append(
        node(
          "p",
          "payment-discount-note",
          this.t("paymentDiscountApplied", { percent: Number(quote.discount_percent || 0) }),
        ),
      );
    }

    const details = node("div", "payment-details");
    if (this.method === "visa") {
      details.append(
        node("span", "subscription-field-label", this.t("paymentDetails")),
        node("pre", "payment-details-text", quote.payment_details || this.t("paymentDetailsMissing")),
      );
    } else {
      const source = safeQrSource(quote.qr?.image_data_url);
      details.append(node("span", "subscription-field-label", this.t("paymentQr")));
      if (source) {
        const image = node("img", "payment-qr");
        image.src = source;
        image.alt = this.t("paymentQr");
        details.append(image);
      } else {
        details.append(node("p", "muted", this.t("paymentQrMissing")));
      }
    }
    card.append(details);

    const upload = node("label", "payment-upload");
    upload.setAttribute("for", "payment-screenshot");
    upload.append(
      node("span", "payment-upload-mark", this.screenshotDataUrl ? "✓" : "+"),
      node("strong", "", this.screenshotName || this.t("paymentScreenshot")),
      node("small", "", this.t("paymentScreenshotHint")),
    );
    const input = node("input", "sr-only");
    input.id = "payment-screenshot";
    input.type = "file";
    input.accept = "image/jpeg,image/png,image/webp";
    input.disabled = this.submitting || !this.canCheckout();
    input.addEventListener("change", () => this.selectScreenshot(input.files?.[0]));
    upload.append(input);
    card.append(upload);

    if (this.errorCode) card.append(node("p", "form-error", this.t(this.errorCode)));
    const submit = node(
      "button",
      "primary-button payment-submit",
      this.submitting ? this.t("paymentSending") : this.t("paymentSubmit"),
    );
    submit.id = "payment-submit";
    submit.type = "button";
    submit.disabled = this.submitting || !this.canCheckout() || !this.screenshotDataUrl;
    submit.addEventListener("click", () => this.submit());
    const status = node("p", "payment-status muted");
    status.id = "payment-status";
    status.setAttribute("role", "status");
    card.append(submit, status);
    return card;
  }
}
