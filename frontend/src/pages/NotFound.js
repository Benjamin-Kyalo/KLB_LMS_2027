import React from "react";
import { Link } from "react-router-dom";
import PageIntro from "../components/common/PageIntro";

export default function NotFound() {
  return (
    <>
      <PageIntro title="Page not found" text="The page you requested is not available." />
      <section className="section">
        <div className="container narrow">
          <p>Return to the KLB Learn home page and choose a page from the navigation.</p>
          <Link className="button button-primary" to="/">
            Go to home
          </Link>
        </div>
      </section>
    </>
  );
}
