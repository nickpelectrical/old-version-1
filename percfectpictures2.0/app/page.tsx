export default function Page() {
  return (
    <div className='bg-zinc-950 min-h-screen text-white p-8'>
      <h1 className='text-5xl font-bold text-center'>🎨 Percfect Pictures 2.0</h1>
      <p className='text-center text-violet-400'>URVILLAIN IMAGINE V2.3 • Powered by Grok</p>
      <textarea className='w-full h-32 bg-zinc-900 p-4 mt-8' placeholder='Your creative prompt here...' />
      <button className='bg-violet-600 px-8 py-4 mt-4 w-full text-xl'>Generate 10 Images</button>
      <div className='grid grid-cols-5 gap-4 mt-8'>
        {Array.from({length: 10}).map((_, i) => (
          <div key={i} className='relative'>
            <img src='https://picsum.photos/id/2 0/200' className='rounded-xl blur-md' />
            <button className='absolute bottom-2 left-2 bg-white text-black px-3 py-1 text-xs'>Unlock</button>
          </div>
        ))}
      </div>
    </div>
  );
}
