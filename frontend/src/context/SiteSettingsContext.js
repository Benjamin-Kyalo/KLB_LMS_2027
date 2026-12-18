import React, { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api } from "../api/client";

const defaults = {
  brand_name: "KLB Learn",
  organization_name: "Kenya Literature Bureau PLC",
  account_action_label: "Sign In",
  home_heading: "Learning resources. Practice. Progress.",
  home_supporting: "A digital learning space for accessing educational resources and learning activities.",
  home_primary_cta: "Sign In",
  home_secondary_cta: "Explore Learning Resources",
  footer_intro: "A digital learning platform for educational resources and learning activities.",
  footer_institutional: "A digital learning service of Kenya Literature Bureau PLC.",
  support_email: "",
  support_phone: "",
  marquee_text: "",
  marquee_enabled: false,
  logo_url: "/assets/brand/klb-logo-full.png",
  favicon_url: "/assets/brand/klb-favicon.png",
  hero_image_url: "",
};

const SiteSettingsContext = createContext(defaults);

export function SiteSettingsProvider({ children }) {
  const [settings, setSettings] = useState(defaults);

  useEffect(() => {
    let active = true;
    api.get("/api/site-settings/")
      .then((data) => {
        if (!active) return;
        setSettings({
          ...defaults,
          ...data,
          logo_url: data.logo_url || defaults.logo_url,
          favicon_url: data.favicon_url || defaults.favicon_url,
        });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    document.title = `${settings.brand_name} | ${settings.organization_name}`;
    if (!settings.favicon_url) return;
    let link = document.querySelector("link[rel='icon']");
    if (!link) {
      link = document.createElement("link");
      link.rel = "icon";
      document.head.appendChild(link);
    }
    link.href = settings.favicon_url;
  }, [settings.brand_name, settings.organization_name, settings.favicon_url]);

  const value = useMemo(() => ({ settings, setSettings }), [settings]);
  return <SiteSettingsContext.Provider value={value}>{children}</SiteSettingsContext.Provider>;
}

export function useSiteSettings() {
  return useContext(SiteSettingsContext);
}
