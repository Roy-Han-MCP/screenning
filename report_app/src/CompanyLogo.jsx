import React from "react";

export function CompanyLogo({ name }) {
  return <span className="company-logo" aria-hidden="true"><b>{name.slice(0, 1)}</b></span>;
}
