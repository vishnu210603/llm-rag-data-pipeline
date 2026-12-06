export const metrics = [
  ["Total orders", "125,840"],
  ["Delivered GMV", "₹4.82 Cr"],
  ["Average order value", "₹383"],
  ["Cancellation rate", "4.2%"],
];

export const cities = [
  { city: "Bangalore", gmv: 112 },
  { city: "Delhi", gmv: 92 },
  { city: "Mumbai", gmv: 81 },
  { city: "Hyderabad", gmv: 65 },
  { city: "Chennai", gmv: 48 },
];

export type Message = {
  role: "user" | "assistant";
  text: string;
  chart?: boolean;
};

export const suggestions = [
  "Top cities by GMV",
  "Most popular cuisines",
  "Delivery performance",
  "Cancellation analysis",
];

export function demoAnswer(q: string): Message {
  const chart = /gmv|revenue/i.test(q);

  return {
    role: "assistant",
    chart,
    text: chart
      ? "Demo result: Bangalore leads the illustrative city revenue dataset. Values are in lakh rupees."
      : "Demo mode: your question has been received. Connect the FastAPI backend to retrieve actual business or customer review data.",
  };
}