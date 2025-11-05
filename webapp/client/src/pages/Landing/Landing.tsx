import React from 'react';
import { LandingWrapper } from './Landing.style';
import Layout from 'layout/Layout';
import { Typography } from 'antd';
import meme from 'assets/meme.jpeg';

const { Title } = Typography;

const LandingPage: React.FC<{}> = () => {
  return (
    <Layout>
      <LandingWrapper>
        <div id="home-left">
          <Title>Talent Skill Analysis & Job Matching</Title>
          <p>
            Designed by <strong>Amine Kraiem</strong>, an engineering student at <strong>ENICarthage</strong>, as part of his end-of-study internship project at <strong>“Meta Carthage.”</strong>
          </p>
          <p>
            An AI-driven system that analyzes resumes and compares candidate skills to job requirements saving time and enhancing recruitment precision.
          </p>
        </div>
        <div id="home-right">
          <img src={meme} width="400px" alt="AI recruitment" />
        </div>
      </LandingWrapper>
    </Layout>
  );
};

export default LandingPage;
