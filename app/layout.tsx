import "./globals.css";
import NavBar from "./components/NavBar";

export const metadata = {
  title: "NBA Pickfinder",
  description: "Player Search, Value Props, AI Pairs",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-black text-white">
        <NavBar />
        {children}
      </body>
    </html>
  );
}
