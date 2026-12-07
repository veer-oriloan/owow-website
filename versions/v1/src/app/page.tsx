import { Experience } from "@/components/Experience";
import { Nav } from "@/components/Nav";
import { Story } from "@/components/sections/Story";
import { Senses } from "@/components/sections/Senses";
import { Field } from "@/components/sections/Field";
import { Closing } from "@/components/sections/Closing";

export default function Home() {
  return (
    <>
      <Experience />
      <Nav />
      <main className="relative z-10">
        <Story />
        <Senses />
        <Field />
        <Closing />
      </main>
    </>
  );
}
