import { isValidEmail, isNonEmpty } from "@/utils/validation";

type RuleResult = true | string;
type Rule = (value: unknown) => RuleResult;

export function requiredRule(label: string): Rule {
  return (value) => isNonEmpty(value) || `${label} is required`;
}

export function emailRule(label = "Email"): Rule {
  return (value) => {
    const text = String(value ?? "").trim();
    if (!text) return `${label} is required`;
    return isValidEmail(text) || `Enter a valid ${label.toLowerCase()}`;
  };
}

export function minLengthRule(label: string, min: number): Rule {
  return (value) => {
    const text = String(value ?? "").trim();
    if (text.length < min) return `${label} must be at least ${min} characters`;
    return true;
  };
}

export async function validateFormRef(
  formRef: { validate: () => Promise<{ valid: boolean }> } | null | undefined
): Promise<boolean> {
  if (!formRef) return false;
  const result = await formRef.validate();
  return result.valid;
}
