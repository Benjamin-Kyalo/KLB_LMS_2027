import { useEffect } from "react";

export default function InteractionEnhancements() {
  useEffect(() => {
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const finePointer = window.matchMedia("(pointer: fine)").matches;
    if (reducedMotion) return undefined;

    let cursor;
    if (finePointer) {
      cursor = document.createElement("span");
      cursor.className = "premium-cursor";
      cursor.setAttribute("aria-hidden", "true");
      document.body.appendChild(cursor);

      let x = -100;
      let y = -100;
      let frame;

      const moveCursor = (event) => {
        x = event.clientX;
        y = event.clientY;
        if (frame) return;
        frame = window.requestAnimationFrame(() => {
          cursor.style.transform = `translate3d(${x - 7}px, ${y - 7}px, 0)`;
          frame = null;
        });
      };

      const enterInteractive = () => cursor.classList.add("is-active");
      const leaveInteractive = () => cursor.classList.remove("is-active");
      const interactiveElements = document.querySelectorAll("a, button, input, select, textarea, summary");

      interactiveElements.forEach((element) => {
        element.addEventListener("mouseenter", enterInteractive);
        element.addEventListener("mouseleave", leaveInteractive);
      });
      window.addEventListener("mousemove", moveCursor, { passive: true });

      window.__premiumCursorCleanup = () => {
        window.removeEventListener("mousemove", moveCursor);
        interactiveElements.forEach((element) => {
          element.removeEventListener("mouseenter", enterInteractive);
          element.removeEventListener("mouseleave", leaveInteractive);
        });
        cursor.remove();
      };
    }

    const magneticElements = finePointer
      ? document.querySelectorAll(".button-primary, .header-signin")
      : [];
    const magneticCleanups = [];
    magneticElements.forEach((element) => {
      const move = (event) => {
        const rect = element.getBoundingClientRect();
        const x = event.clientX - (rect.left + rect.width / 2);
        const y = event.clientY - (rect.top + rect.height / 2);
        element.style.transform = `translate(${x * 0.08}px, ${y * 0.08}px)`;
      };
      const reset = () => {
        element.style.transform = "";
      };
      element.addEventListener("mousemove", move);
      element.addEventListener("mouseleave", reset);
      magneticCleanups.push(() => {
        element.removeEventListener("mousemove", move);
        element.removeEventListener("mouseleave", reset);
      });
    });

    const spotlightElements = document.querySelectorAll(
      ".hero, .category-card, .feature-card, .contact-card-featured"
    );
    const spotlightCleanups = [];
    spotlightElements.forEach((element) => {
      const move = (event) => {
        const rect = element.getBoundingClientRect();
        element.style.setProperty("--spotlight-x", `${event.clientX - rect.left}px`);
        element.style.setProperty("--spotlight-y", `${event.clientY - rect.top}px`);
      };
      const enter = () => element.classList.add("is-spotlighted");
      const leave = () => element.classList.remove("is-spotlighted");
      element.addEventListener("mousemove", move);
      element.addEventListener("mouseenter", enter);
      element.addEventListener("mouseleave", leave);
      spotlightCleanups.push(() => {
        element.removeEventListener("mousemove", move);
        element.removeEventListener("mouseenter", enter);
        element.removeEventListener("mouseleave", leave);
      });
    });

    const tiltElements = finePointer
      ? document.querySelectorAll(".hero-figure, .feature-card, .category-card")
      : [];
    const tiltCleanups = [];
    tiltElements.forEach((element) => {
      const tilt = (event) => {
        const rect = element.getBoundingClientRect();
        const px = (event.clientX - rect.left) / rect.width - 0.5;
        const py = (event.clientY - rect.top) / rect.height - 0.5;
        element.style.transform = `perspective(900px) rotateX(${py * -2.2}deg) rotateY(${px * 2.2}deg) translateY(-2px)`;
      };
      const reset = () => {
        element.style.transform = "";
      };
      element.addEventListener("mousemove", tilt);
      element.addEventListener("mouseleave", reset);
      tiltCleanups.push(() => {
        element.removeEventListener("mousemove", tilt);
        element.removeEventListener("mouseleave", reset);
      });
    });

    return () => {
      magneticCleanups.forEach((cleanup) => cleanup());
      spotlightCleanups.forEach((cleanup) => cleanup());
      tiltCleanups.forEach((cleanup) => cleanup());
      if (window.__premiumCursorCleanup) {
        window.__premiumCursorCleanup();
        delete window.__premiumCursorCleanup;
      }
    };
  }, []);

  return null;
}
