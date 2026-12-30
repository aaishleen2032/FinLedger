import {
  Home,
  ShoppingBasket,
  Car,
  Utensils,
  UtilityPole,
  Wallet,
  ShoppingBag,
  HeartPulse,
  CircleEllipsis,
  Target,
  Plane,
  ShieldCheck,
  Briefcase,
} from "lucide-react";
const groups = [
  [/rent|hous|home|deposit/i, Home, "sage"],
  [/food|groc|market/i, ShoppingBasket, "wheat"],
  [/transport|fuel|cab/i, Car, "clay"],
  [/dining|restaurant|coffee/i, Utensils, "clay"],
  [/insurance|emergency|reserve/i, ShieldCheck, "sage"],
  [/travel|vacation/i, Plane, "sky"],
  [/utilit|bill|internet|broadband/i, UtilityPole, "sky"],
  [/salary|freelance/i, Briefcase, "sage"],
  [/health|pharma/i, HeartPulse, "clay"],
  [/shop|books/i, ShoppingBag, "wheat"],
  [/saving|loan|pay/i, Wallet, "sage"],
];
export default function Category({ name, goal = false }) {
  const [, Icon, tone] = groups.find(([pattern]) => pattern.test(name)) || [
    null,
    goal ? Target : CircleEllipsis,
    "sage",
  ];
  return (
    <span className={"categoryIcon " + tone} aria-hidden="true">
      <Icon />
    </span>
  );
}
