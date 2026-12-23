import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

const LINK = 'font-semibold text-emerald underline';

const STEPS: [title: string, text: ReactNode][] = [
  [
    'Add a template',
    <>
      On{' '}
      <Link to="/templates" className={LINK}>
        Templates
      </Link>
      , upload an MP4 or MOV in which one person says a name, and type that name. Then add the
      signed consent file and confirm where the name is spoken.
    </>,
  ],
  [
    'Prepare the sheet',
    'Use .xlsx or .csv with column titles in the first row, one column for names and one for IDs. Each ID must be different, because it becomes the video’s file name.',
  ],
  [
    'Create the batch',
    <>
      Choose{' '}
      <Link to="/batches/new" className={LINK}>
        New batch
      </Link>
      , upload the sheet and check the rows that will be skipped.
    </>,
  ],
  [
    'Check the preview',
    'The first video is made before the others. Watch it, correct how the name is spelled for the voice, and approve it. Nothing else is made until you do.',
  ],
  [
    'Download the videos',
    'Open the batch when it is finished. Download one video, or all of them as a ZIP with a list.',
  ],
];

const PROBLEMS: [question: string, answer: string][] = [
  [
    'The first preview is slow',
    'After a restart the AI models have to load, which takes a few minutes. The next videos are faster.',
  ],
  [
    'A name sounds wrong',
    'Pause the batch, edit the row and write the name the way it sounds in “Spoken name”. The video is made again.',
  ],
  [
    'A second “जी” is heard after short names',
    'The marked part of an older template ends before the template’s own “जी”. Upload the template again, or move the end of the marked part to after the “जी”.',
  ],
  [
    'Some videos failed',
    'The batch page groups them by reason. “Retry failed” makes only those again.',
  ],
  [
    'Rows were skipped',
    'The name or ID was empty, repeated, too long, or had characters that are not English or Hindi letters.',
  ],
  [
    'Nothing is being made',
    'Settings shows whether the video worker is running. If it is not, run scripts/dev_up.sh again.',
  ],
];

/** Short guide: the five steps from a template to finished videos, and common problems. */
export function HelpPage() {
  return (
    <div className="max-w-3xl space-y-4">
      <section className="rounded-card border bg-card p-5">
        <h2 className="mb-3 font-semibold">Make your first videos</h2>
        <ol className="list-decimal space-y-3 pl-5 text-sm">
          {STEPS.map(([title, text]) => (
            <li key={title}>
              <p className="font-semibold">{title}</p>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>
      <section className="rounded-card border bg-card p-5">
        <h2 className="mb-3 font-semibold">If something goes wrong</h2>
        <dl className="space-y-3 text-sm">
          {PROBLEMS.map(([question, answer]) => (
            <div key={question}>
              <dt className="font-semibold">{question}</dt>
              <dd>{answer}</dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  );
}
