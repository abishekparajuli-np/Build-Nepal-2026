import React from 'react';
import { motion } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import FarmBackground from '../components/FarmBackground';
import Mascot from '../components/Mascot';

export default function Landing() {
  const navigate = useNavigate();

  return (
    <div style={{ position: 'relative', minHeight: '100vh', overflow: 'hidden' }}>
      <FarmBackground />
      
      <div style={{ 
        position: 'relative', 
        zIndex: 10, 
        display: 'flex', 
        flexDirection: 'column', 
        alignItems: 'center', 
        paddingTop: '10vh',
        textAlign: 'center'
      }}>
        <motion.div
          initial={{ opacity: 0, y: -50 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
        >
          <h1 style={{ 
            fontSize: '5rem', 
            background: 'linear-gradient(135deg, var(--color-forest), var(--color-meadow))',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            marginBottom: '1rem',
            filter: 'drop-shadow(2px 4px 6px rgba(0,0,0,0.1))'
          }}>FarmWatch</h1>
          <p style={{ fontSize: '1.5rem', color: 'var(--color-dark)', maxWidth: '600px', margin: '0 auto 3rem' }}>
            Next-generation drone-based precision agriculture. 
            Analyze crop health, detect diseases, and thermal imaging in real-time.
          </p>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.4, duration: 0.5 }}
        >
          <button 
            className="btn btn-primary" 
            style={{ fontSize: '1.5rem', padding: '1rem 3rem', borderRadius: '50px', animation: 'pulseGlow 2s infinite' }}
            onClick={() => navigate('/upload')}
          >
            Start Analysis
          </button>
        </motion.div>

        <div style={{ 
          display: 'flex', 
          gap: '2rem', 
          marginTop: '5rem', 
          flexWrap: 'wrap', 
          justifyContent: 'center',
          padding: '0 2rem' 
        }}>
          {['Vegetation Analysis', 'Disease Detection', 'Thermal Imaging'].map((feature, i) => (
            <motion.div 
              key={feature}
              className="glass-panel"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.6 + (i * 0.2) }}
              style={{ padding: '2rem', width: '250px' }}
            >
              <h3 style={{ color: 'var(--color-forest)', marginBottom: '1rem' }}>{feature}</h3>
              <p style={{ fontSize: '0.9rem' }}>Advanced AI-driven insights to maximize your yield and protect your crops.</p>
            </motion.div>
          ))}
        </div>
      </div>

      <div style={{ position: 'absolute', bottom: '5%', right: '10%', zIndex: 20 }}>
        <Mascot state="idle" />
      </div>
    </div>
  );
}
